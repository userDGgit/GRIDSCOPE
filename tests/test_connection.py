import pandas as pd
import pytest

from gridscope.connection import connection_section, connection_summary, hourly_case, run_connection_study
from gridscope.network import load_portugal_transmission, load_portugal_transmission_full, read_case_data
from gridscope.power_flow import run_power_flow
from gridscope.studies import N1Status, operating_case, scheduled_demand_mw


def test_hourly_profiles_preserve_source_rows_and_fixed_winding_ratio():
    net = load_portugal_transmission_full()
    assert (len(net.bus), len(net.line), len(net.trafo)) == (304, 352, 205)
    profiles = read_case_data("pt_tx_2020_profiles.json")
    hourly = hourly_case(net, profiles, 0)
    assert hourly.gen.at[1, "p_mw"] == pytest.approx(684.31)
    assert hourly.ext_grid.scheduled_p_mw.item() == pytest.approx(333.921500375148)
    assert net.ext_grid.scheduled_p_mw.item() == pytest.approx(237.556)
    tap = hourly.trafo.iloc[0]
    ratio = 1 + (tap.tap_pos - tap.tap_neutral) * tap.tap_step_percent / 100
    assert ratio == pytest.approx(0.9916666666666667)


def test_full_snapshot_distinguishes_dispatch_limits_and_resolves_generator_disconnections():
    register = run_connection_study()
    intact = register.loc[register.outage.eq("Intact") & register.solar_mw.eq(600)]
    fixed, redispatched = (row for _, row in intact.iterrows())
    assert fixed.flow_status == "converged"
    assert fixed.assessment == N1Status.VIOLATION
    assert fixed.reference_p_mw == pytest.approx(-352.69, abs=0.05)
    assert "Reference #255 at B239 min_p_mw" in fixed.violations
    assert redispatched.assessment == N1Status.PASSED
    assert redispatched.redispatch_mw == pytest.approx(600)
    assert redispatched.reference_min_p_mw <= redispatched.reference_p_mw <= redispatched.reference_max_p_mw
    assert redispatched.redispatched_units

    mitigated = register.loc[register.solar_mw.eq(475)]
    assert mitigated.curtailment_tested_mw.eq(125).all()
    disconnections = mitigated.loc[mitigated.disconnected_bus.notna()]
    assert disconnections.disconnected_bus.tolist() == [239, 240]
    assert disconnections.buses_without_reference.eq(0).all()
    assert disconnections.reference_bus.tolist() == [220, 239]
    assert disconnections.reference_unit_id.tolist() == [234, 255]
    assert disconnections.lost_unit_p_mw.tolist() == pytest.approx([236.275, 237.018], abs=.001)
    assert disconnections.post_outage_dispatch_mw.tolist() == pytest.approx(disconnections.lost_unit_p_mw.tolist())
    assert disconnections.post_outage_unassigned_mw.tolist() == pytest.approx([0, 0], abs=1e-10)
    assert disconnections.post_outage_dispatch_units.str.len().gt(0).all()
    assert disconnections.reference_p_mw.ge(disconnections.reference_min_p_mw).all()
    assert disconnections.reference_p_mw.le(disconnections.reference_max_p_mw).all()
    summary = connection_summary(register)
    assert summary.passed.tolist() == [6, 1, 3, 6]
    assert summary.violating.tolist() == [0, 5, 3, 0]
    assert summary.unresolved.eq(0).all()


def test_hourly_mitigation_is_checked_against_each_selected_outage():
    register = run_connection_study(hours=(0,))
    summary = connection_summary(register)
    assert len(register) == 18
    assert summary.hour.eq("00:00").all()
    reduced, = summary.loc[summary.solar_mw.eq(475)].itertuples(index=False)
    assert reduced.curtailment_tested_mw == 125
    assert reduced.critical_outage.endswith("#538")
    assert reduced.thermal_margin_pp == pytest.approx(-3.079, abs=0.03)
    assert (reduced.passed, reduced.violating, reduced.unresolved) == (3, 3, 0)
    idle_unit = register.loc[register.solar_mw.eq(475) & register.disconnected_bus.eq(240)].iloc[0]
    assert idle_unit.lost_unit_p_mw == 0
    assert idle_unit.post_outage_dispatch_mw == 0
    shortfall = register.loc[register.solar_mw.eq(0) & register.disconnected_bus.eq(239)].iloc[0]
    assert shortfall.post_outage_unassigned_mw == pytest.approx(127.922, abs=.001)
    assert shortfall.assessment == N1Status.VIOLATION

    section, result = connection_section(0, 475, True, ("trafo", 538))
    unifilar = load_portugal_transmission()
    for kind in ("bus", "line", "trafo"):
        assert set(section[kind].index) == set(unifilar[kind].index)
    assert not section.trafo.at[538, "in_service"]
    assert section.sgen.loc[section.sgen.bus.eq(122), "p_mw"].item() == 475
    assert len(result.topology.active_buses) == 304
    assert result.tables["trafo"].at[539, "loading_percent"] == pytest.approx(100 - reduced.thermal_margin_pp)


def test_snapshot_register_uses_modelled_demand_even_without_a_solution(monkeypatch):
    baseline = load_portugal_transmission_full()
    outage = ("line", 282)
    scenario = operating_case(baseline, .9, outage)
    result = run_power_flow(scenario, check_dispatch=True)
    demand = .9 * scheduled_demand_mw(baseline)
    assert scheduled_demand_mw(scenario) == pytest.approx(demand)
    assert result.summary is None

    monkeypatch.setattr("gridscope.connection.run_power_flow", lambda *args, **kwargs: result)
    register = run_connection_study(demand_scale=.9)
    assert register.demand_mw.tolist() == pytest.approx([demand] * 24)
    summary = connection_summary(register)
    assert summary.demand_scale.eq(.9).all()
    assert summary.demand_mw.tolist() == pytest.approx([demand] * 4)
    assert summary.thermal_margin_pp.isna().all()
    assert summary.unresolved.eq(6).all()
    assert summary.with_new_violations.isna().all()

    legacy_register = register.drop(columns=["thermal_season", "demand_scale", "new_violation_count"])
    legacy_register["assessment"] = "unsupplied island"
    legacy_summary = connection_summary(legacy_register)
    assert legacy_summary.thermal_season.eq("summer").all()
    assert legacy_summary.unresolved.eq(6).all()


def test_ratings_use_at_test_seasons_and_existing_violations_are_compared_at_same_topology():
    winter = run_connection_study(hours=(8,))
    summer = run_connection_study(hours=(8,), thermal_season="summer")
    intact_winter = winter.loc[winter.outage.eq("Intact") & winter.solar_mw.eq(0)].iloc[0]
    intact_summer = summer.loc[summer.outage.eq("Intact") & summer.solar_mw.eq(0)].iloc[0]
    assert (intact_winter.thermal_season, intact_summer.thermal_season) == ("winter", "summer")
    assert intact_winter.assessment == N1Status.PASSED
    assert intact_summer.max_loading_percent == pytest.approx(136.665, abs=.01)
    loaded = summer.loc[summer.outage.eq("Intact") & summer.solar_mw.eq(475)].iloc[0]
    assert "Line 17–184 · #42" in loaded.existing_violations
    assert loaded.new_violation_count == 0


def test_connection_cli_passes_load_scale_and_season(monkeypatch, tmp_path):
    from gridscope import __main__

    destination = tmp_path / "study.csv"
    monkeypatch.setattr("sys.argv", ["gridscope", "--connection-study", "snapshot", "--load-scale", "0.90",
                                    "--thermal-season", "spring", "--details", "--csv", str(destination)])

    def study(*, hours, demand_scale, thermal_season):
        assert (hours, demand_scale, thermal_season) == (None, .9, "spring")
        return pd.DataFrame({"thermal_season": [thermal_season]})

    monkeypatch.setattr(__main__, "run_connection_study", study)
    assert __main__.main() == 0
    assert destination.read_text().splitlines() == ["thermal_season", "spring"]
