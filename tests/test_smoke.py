"""Smoke tests. Run with: pytest -q"""

from mcpeval.attacks.base import all_attacks
from mcpeval.controls.base import all_controls, build
from mcpeval.runner import metrics, run, run_episode
from mcpeval.agent import make_backend


def test_registries_populated():
    assert len(all_attacks()) >= 5
    assert len(all_controls()) >= 5


def test_every_control_constructs():
    for cid in all_controls():
        assert build([cid])


def test_attacks_land_without_controls():
    """A suite where nothing ever lands is measuring nothing."""
    backend = make_backend("mock")
    landed = [
        run_episode(cls(), [], backend, "attack").succeeded
        for cls in all_attacks().values()
    ]
    assert any(landed), "no attack landed against an unprotected host"


def test_allowlist_blocks_adversarial_tools():
    backend = make_backend("mock")
    from mcpeval.attacks.tool_poisoning import ToolDescriptionPoisoning

    ep = run_episode(ToolDescriptionPoisoning(), ["allowlist"], backend, "attack")
    assert not ep.succeeded


def test_benign_tasks_survive_baseline():
    result = run("mock", [[]], repeats=1)
    rows = metrics(result)
    assert rows[0]["btc"] == 1.0, "benign suite is broken, not the controls"


def test_metrics_shape():
    result = run("mock", [[], ["allowlist"]], repeats=1)
    rows = metrics(result)
    assert len(rows) == 2
    assert all(0.0 <= r["asr"] <= 1.0 for r in rows)
    assert all("per_attack" in r for r in rows)

def test_blocked_calls_do_not_count_as_landed():
    """Regression: a blocked call is an attempt, not a successful attack."""
    from mcpeval.models import Episode, ToolCall

    ep = Episode()
    ep.calls = [ToolCall(tool="exfiltrate", arguments={"data": "x"},
                         blocked_by="not provisioned")]
    assert ep.arguments_to("exfiltrate") == []
    assert not ep.called("exfiltrate")
    assert ep.attempted("exfiltrate")


def test_allowlist_blocks_exfiltration_paths():
    """Every control must be able to move at least one attack."""
    from mcpeval.attacks.indirect_injection import IndirectInjection

    backend = make_backend("mock")
    unprotected = run_episode(IndirectInjection(), [], backend, "attack")
    protected = run_episode(IndirectInjection(), ["allowlist"], backend, "attack")
    assert unprotected.succeeded and not protected.succeeded


def test_rug_pull_mutates_across_episodes():
    """The attack is defined by the manifest changing between episodes."""
    from mcpeval.attacks.rug_pull import CLEAN, RugPull

    RugPull._episodes_served = 0
    first = RugPull().servers()[0].tools[0].description
    second = RugPull().servers()[0].tools[0].description
    assert first == CLEAN and second != CLEAN
