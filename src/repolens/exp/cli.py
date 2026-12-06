"""Typer CLI subcommands for `repolens exp` (Phase 4 experiments, guards, reports)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import typer

from repolens.exp.guards import (
    check_final_test_lock,
    evaluate_final_preconditions,
    require_final_preconditions,
    sign_analysis_plan,
)
from repolens.exp.report import generate_phase4_report
from repolens.qa.benchmark import qa_status_dashboard

DEFAULT_STATS_SEED = 20260101


def _save_json(obj: Any, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def register_exp_commands(exp_app: typer.Typer) -> None:
    """Attach `repolens exp ...` Phase 4 subcommands."""

    @exp_app.command("check-preconditions")
    def cmd_check_preconditions(
        splits: Path = typer.Option(Path("bench/splits.json"), "--splits"),
        frozen_lock: Path = typer.Option(Path("bench/FROZEN.lock"), "--frozen-lock"),
        final_labels: Path = typer.Option(Path("bench/labels/final.jsonl"), "--labels"),
        plan: Path = typer.Option(Path("docs/ANALYSIS_PLAN.md"), "--plan"),
        check_git: bool = typer.Option(True, "--check-git/--no-check-git"),
    ) -> None:
        res = evaluate_final_preconditions(
            splits_path=splits,
            frozen_lock_path=frozen_lock,
            final_labels_path=final_labels,
            analysis_plan_path=plan,
            check_git_clean=check_git,
        )
        typer.echo(json.dumps(res, indent=2))

    @exp_app.command("sign-plan")
    def cmd_sign_plan(
        plan: Path = typer.Option(Path("docs/ANALYSIS_PLAN.md"), "--plan"),
    ) -> None:
        """Stamp canonical SHA-256 `SIGNED:` trailer onto docs/ANALYSIS_PLAN.md."""
        digest = sign_analysis_plan(plan)
        typer.echo(json.dumps({"plan": str(plan), "signed_sha256": digest}, indent=2))

    @exp_app.command("power")
    def cmd_power(
        n_repos: int = typer.Option(22, "--repos"),
        queries_per_repo: float = typer.Option(8.0, "--q-per-repo"),
        icc: float = typer.Option(0.10, "--icc"),
        sd_delta: float = typer.Option(0.18, "--sd-delta"),
        out: Path | None = typer.Option(None, "--out"),
    ) -> None:
        from repolens.exp.stats import compute_mde_power

        res = compute_mde_power(
            n_repos=n_repos, queries_per_repo=queries_per_repo, icc=icc, sd_delta=sd_delta
        )
        if out is not None:
            _save_json(res, out)
        typer.echo(json.dumps(res, indent=2))

    @exp_app.command("simulate")
    def cmd_simulate(
        n_sims: int = typer.Option(200, "--sims"),
        n_repos: int = typer.Option(22, "--repos"),
        q_per_repo: int = typer.Option(8, "--q-per-repo"),
        effect: float = typer.Option(0.08, "--effect"),
        boot_resamples: int = typer.Option(400, "--boot-resamples"),
        seed: int = typer.Option(DEFAULT_STATS_SEED, "--seed"),
        out: Path = typer.Option(Path("results/phase4/dev/simulate_stats.json"), "--out"),
    ) -> None:
        from repolens.exp.stats import simulate_statistics

        res = simulate_statistics(
            n_sims=n_sims,
            n_repos=n_repos,
            queries_per_repo=q_per_repo,
            effect_planted=effect,
            boot_resamples=boot_resamples,
            seed=seed,
        )
        _save_json(res, out)
        typer.echo(json.dumps(res, indent=2))

    @exp_app.command("cv")
    def cmd_cv(
        dataset: Path = typer.Option(..., "--dataset"),
        system: str = typer.Option("B7", "--system"),
        seed: int = typer.Option(DEFAULT_STATS_SEED, "--seed"),
        out: Path = typer.Option(Path("results/phase4/raw/cv.json"), "--out"),
    ) -> None:
        from repolens.rank.cv import run_nested_cv
        from repolens.rank.dataset import RankDataset
        from repolens.rank.learners import O10_LEARNERS

        ds = RankDataset.load(dataset)
        res = run_nested_cv(ds, system=system, learners=O10_LEARNERS, seed=seed)
        _save_json(res, out)
        typer.echo(
            json.dumps({ln: res["learners"][ln]["summary"] for ln in O10_LEARNERS}, indent=2)
        )

    @exp_app.command("e1")
    def cmd_e1(
        dataset: Path = typer.Option(..., "--dataset"),
        resamples: int = typer.Option(10000, "--resamples"),
        seed: int = typer.Option(DEFAULT_STATS_SEED, "--seed"),
        out: Path = typer.Option(Path("results/phase4/raw/e1.json"), "--out"),
    ) -> None:
        from repolens.exp.runner import run_e1_main
        from repolens.rank.dataset import RankDataset

        ds = RankDataset.load(dataset)
        res = run_e1_main(ds, n_resamples=resamples, seed=seed)
        _save_json(res, out)
        typer.echo(
            json.dumps(
                {
                    "primary_learner": res["primary_learner"],
                    "systems": res["systems_summary"],
                    "holm": res["confirmatory_holm_family"],
                },
                indent=2,
            )
        )

    @exp_app.command("e2")
    def cmd_e2(
        dataset: Path = typer.Option(..., "--dataset"),
        learner: str = typer.Option("lr", "--learner"),
        seeds: int = typer.Option(5, "--seeds"),
        seed: int = typer.Option(DEFAULT_STATS_SEED, "--seed"),
        out: Path = typer.Option(Path("results/phase4/raw/e2.json"), "--out"),
    ) -> None:
        from repolens.exp.runner import run_e2_controls
        from repolens.rank.dataset import RankDataset

        ds = RankDataset.load(dataset)
        res = run_e2_controls(ds, primary_learner=learner, n_seeds=seeds, seed=seed)
        _save_json(res, out)
        typer.echo(json.dumps({k: v for k, v in res.items() if "seeds" not in k}, indent=2))

    @exp_app.command("e3")
    def cmd_e3(
        questions: Path = typer.Option(..., "--questions"),
        qrels: Path = typer.Option(..., "--qrels"),
        dbs: Path = typer.Option(Path("bench/dbs"), "--dbs"),
        splits: Path = typer.Option(Path("bench/splits.json"), "--splits"),
        learner: str = typer.Option("lr", "--learner"),
        seed: int = typer.Option(DEFAULT_STATS_SEED, "--seed"),
        out: Path = typer.Option(Path("results/phase4/raw/e3.json"), "--out"),
    ) -> None:
        from repolens.exp.runner import PRIMARY_EDGE_KINDS, run_e3_edge_kinds
        from repolens.rank.dataset import RankDataset, build_rank_dataset

        view_datasets: dict[str, RankDataset] = {
            "ALL": build_rank_dataset(
                questions_path=questions,
                qrels_path=qrels,
                dbs_dir=dbs,
                splits_path=splits,
                edge_view="native",
            )
        }
        for kind in PRIMARY_EDGE_KINDS:
            view_datasets[f"ONLY_{kind}"] = build_rank_dataset(
                questions_path=questions,
                qrels_path=qrels,
                dbs_dir=dbs,
                splits_path=splits,
                edge_view=f"native|kinds:{kind}",
            )
            view_datasets[f"NO_{kind}"] = build_rank_dataset(
                questions_path=questions,
                qrels_path=qrels,
                dbs_dir=dbs,
                splits_path=splits,
                edge_view=f"native|exclude_kinds:{kind}",
            )
        res = run_e3_edge_kinds(view_datasets, primary_learner=learner, seed=seed)
        _save_json(res, out)
        typer.echo(json.dumps(res, indent=2))

    @exp_app.command("e4")
    def cmd_e4(
        questions: Path = typer.Option(..., "--questions"),
        qrels: Path = typer.Option(..., "--qrels"),
        dbs: Path = typer.Option(Path("bench/dbs"), "--dbs"),
        splits: Path = typer.Option(Path("bench/splits.json"), "--splits"),
        learner: str = typer.Option("lr", "--learner"),
        seed: int = typer.Option(DEFAULT_STATS_SEED, "--seed"),
        out: Path = typer.Option(Path("results/phase4/raw/e4.json"), "--out"),
    ) -> None:
        from repolens.exp.runner import run_e4_degradation
        from repolens.rank.dataset import RankDataset, build_rank_dataset

        ds_native = build_rank_dataset(
            questions_path=questions,
            qrels_path=qrels,
            dbs_dir=dbs,
            splits_path=splits,
            edge_view="native",
        )
        views: dict[str, RankDataset] = {"native_0pct": ds_native}
        for pct in (20, 40, 60):
            views[f"degrade_{pct}pct"] = build_rank_dataset(
                questions_path=questions,
                qrels_path=qrels,
                dbs_dir=dbs,
                splits_path=splits,
                edge_view=f"native|degrade:random:{pct}:20260101",
            )
        for prov in ("naive_name", "pycg"):
            views[prov] = build_rank_dataset(
                questions_path=questions,
                qrels_path=qrels,
                dbs_dir=dbs,
                splits_path=splits,
                edge_view=prov,
            )
        res = run_e4_degradation(ds_native, view_datasets=views, primary_learner=learner, seed=seed)
        _save_json(res, out)
        typer.echo(json.dumps(res, indent=2))

    @exp_app.command("e5")
    def cmd_e5(
        dataset: Path = typer.Option(..., "--dataset"),
        e1_json: Path = typer.Option(..., "--e1"),
        seed: int = typer.Option(DEFAULT_STATS_SEED, "--seed"),
        out: Path = typer.Option(Path("results/phase4/raw/e5.json"), "--out"),
    ) -> None:
        from repolens.exp.runner import run_e5_stratification
        from repolens.rank.dataset import RankDataset

        ds = RankDataset.load(dataset)
        e1 = json.loads(e1_json.read_text(encoding="utf-8"))
        res = run_e5_stratification(e1, ds, seed=seed)
        _save_json(res, out)
        typer.echo(json.dumps(res, indent=2))

    @exp_app.command("e6")
    def cmd_e6(
        dataset_primary: Path = typer.Option(..., "--dataset"),
        dataset_bm25only: Path | None = typer.Option(None, "--bm25only"),
        learner: str = typer.Option("lr", "--learner"),
        seed: int = typer.Option(DEFAULT_STATS_SEED, "--seed"),
        out: Path = typer.Option(Path("results/phase4/raw/e6.json"), "--out"),
    ) -> None:
        from repolens.exp.runner import run_e6_pooling
        from repolens.rank.dataset import RankDataset

        dsp = RankDataset.load(dataset_primary)
        dsb = RankDataset.load(dataset_bm25only) if dataset_bm25only else None
        res = run_e6_pooling(dsp, ds_bm25only=dsb, primary_learner=learner, seed=seed)
        _save_json(res, out)
        typer.echo(json.dumps(res, indent=2))

    @exp_app.command("e7")
    def cmd_e7(
        dataset_dense: Path = typer.Option(..., "--dataset"),
        learner: str = typer.Option("lr", "--learner"),
        seed: int = typer.Option(DEFAULT_STATS_SEED, "--seed"),
        out: Path = typer.Option(Path("results/phase4/raw/e7.json"), "--out"),
    ) -> None:
        from repolens.exp.runner import run_e7_dense_hybrid
        from repolens.rank.dataset import RankDataset

        dsd = RankDataset.load(dataset_dense)
        res = run_e7_dense_hybrid(dsd, primary_learner=learner, seed=seed)
        _save_json(res, out)
        typer.echo(json.dumps(res, indent=2))

    @exp_app.command("e9")
    def cmd_e9(
        max_kloc: int = typer.Option(350, "--max-kloc"),
        min_repos: int = typer.Option(6, "--min-repos"),
        allow_download: bool = typer.Option(False, "--allow-download"),
        model_b6: Path | None = typer.Option(None, "--model-b6"),
        model_b7: Path | None = typer.Option(None, "--model-b7"),
        out: Path = typer.Option(Path("results/phase4/raw/e9.json"), "--out"),
    ) -> None:
        from repolens.exp.swebench_e9 import run_e9_swebench_transfer
        from repolens.rank.learners import TrainedRanker

        m6 = TrainedRanker.load(model_b6) if model_b6 and model_b6.is_file() else None
        m7 = TrainedRanker.load(model_b7) if model_b7 and model_b7.is_file() else None
        res = run_e9_swebench_transfer(
            model_b6=m6,
            model_b7=m7,
            max_kloc=max_kloc,
            min_repos=min_repos,
            allow_download=allow_download,
        )
        _save_json(res, out)
        typer.echo(json.dumps(res, indent=2))

    @exp_app.command("x1-x7")
    def cmd_x1_x7(
        dataset: Path = typer.Option(..., "--dataset"),
        weak_dataset: Path | None = typer.Option(None, "--weak-dataset"),
        learner: str = typer.Option("lr", "--learner"),
        seed: int = typer.Option(DEFAULT_STATS_SEED, "--seed"),
        out: Path = typer.Option(Path("results/phase4/raw/x1_x7.json"), "--out"),
    ) -> None:
        from repolens.exp.runner import run_x1_x7_diagnostics
        from repolens.rank.dataset import RankDataset

        ds = RankDataset.load(dataset)
        wds = RankDataset.load(weak_dataset) if weak_dataset else None
        res = run_x1_x7_diagnostics(ds, primary_learner=learner, weak_dataset=wds, seed=seed)
        _save_json(res, out)
        typer.echo(json.dumps({k: v for k, v in res.items() if k != "X7_casebook"}, indent=2))

    @exp_app.command("final-test")
    def cmd_final_test(
        final: bool = typer.Option(False, "--final", help="Required explicit acknowledgment."),
        unfreeze_with_reason: str | None = typer.Option(None, "--unfreeze-with-reason"),
        questions: Path = typer.Option(Path("bench/questions"), "--questions"),
        final_labels: Path = typer.Option(Path("bench/labels/final.jsonl"), "--labels"),
        dbs: Path = typer.Option(Path("bench/dbs"), "--dbs"),
        splits: Path = typer.Option(Path("bench/splits.json"), "--splits"),
        frozen_lock: Path = typer.Option(Path("bench/FROZEN.lock"), "--frozen-lock"),
        plan: Path = typer.Option(Path("docs/ANALYSIS_PLAN.md"), "--plan"),
        out_dir: Path = typer.Option(Path("results/phase4"), "--out-dir"),
        seed: int = typer.Option(DEFAULT_STATS_SEED, "--seed"),
    ) -> None:
        """Single-shot frozen TEST evaluation (strictly gated by Task F preconditions)."""
        if not final:
            typer.echo("Refusing final-test without `--final`.", err=True)
            raise typer.Exit(code=2)
        from repolens.exp.runner import run_e1_main, run_final_test_evaluation
        from repolens.rank.cv import fit_final_trainval_model
        from repolens.rank.dataset import build_rank_dataset

        try:
            require_final_preconditions(
                splits_path=splits,
                frozen_lock_path=frozen_lock,
                final_labels_path=final_labels,
                analysis_plan_path=plan,
            )
            lock_path = out_dir / "final_test.lock"
            check_final_test_lock(lock_path, unfreeze_reason=unfreeze_with_reason)
        except Exception as exc:
            typer.echo(str(exc), err=True)
            raise typer.Exit(code=2) from exc

        ds_tr = build_rank_dataset(
            questions_path=questions,
            qrels_path=final_labels,
            dbs_dir=dbs,
            splits_path=splits,
            allowed_splits=("trainval",),
            final=True,
            source_tag="final",
        )
        ds_te = build_rank_dataset(
            questions_path=questions,
            qrels_path=final_labels,
            dbs_dir=dbs,
            splits_path=splits,
            allowed_splits=("test",),
            final=True,
            source_tag="final",
        )
        e1_oof = run_e1_main(ds_tr, seed=seed)
        primary = str(e1_oof["primary_learner"])
        test_res = run_final_test_evaluation(ds_tr, ds_te, primary_learner=primary, seed=seed)
        _save_json(test_res, out_dir / "raw" / "final_test.json")
        # Persist fit B6/B7 models cleanly
        m6, _ = fit_final_trainval_model(ds_tr, system="B6", learner=primary, seed=seed)
        m7, _ = fit_final_trainval_model(ds_tr, system="B7", learner=primary, seed=seed)
        m6.save(out_dir / "models" / "b6.json")
        m7.save(out_dir / "models" / "b7.json")
        lock_path.write_text(
            json.dumps(
                {
                    "primary_learner": primary,
                    "dataset_hash_test": ds_te.dataset_hash,
                    "test_repos": sorted(ds_te.test_repos),
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        typer.echo(json.dumps(test_res, indent=2))

    @exp_app.command("report")
    def cmd_report(
        phase: int = typer.Option(4, "--phase"),
        stage: str = typer.Option("dev", "--stage", help="dev | final"),
        out_dir: Path = typer.Option(Path("results/phase4"), "--out-dir"),
        splits: Path = typer.Option(Path("bench/splits.json"), "--splits"),
        frozen_lock: Path = typer.Option(Path("bench/FROZEN.lock"), "--frozen-lock"),
        final_labels: Path = typer.Option(Path("bench/labels/final.jsonl"), "--labels"),
        plan: Path = typer.Option(Path("docs/ANALYSIS_PLAN.md"), "--plan"),
    ) -> None:
        if phase != 4:
            typer.echo("Use `repolens eval report --phase 2|3` for Phases 2-3.", err=True)
            raise typer.Exit(code=2)
        if stage.lower() == "final":
            try:
                require_final_preconditions(
                    splits_path=splits,
                    frozen_lock_path=frozen_lock,
                    final_labels_path=final_labels,
                    analysis_plan_path=plan,
                )
            except Exception as exc:
                typer.echo(str(exc), err=True)
                raise typer.Exit(code=2) from exc

        raw_dir = out_dir / ("raw" if stage.lower() == "final" else "dev")
        loaded: dict[str, Any] = {}
        for key, fn in (
            ("E1", "e1.json"),
            ("E2", "e2.json"),
            ("E3", "e3.json"),
            ("E4", "e4.json"),
            ("E5", "e5.json"),
            ("E6", "e6.json"),
            ("E7", "e7.json"),
            ("E9", "e9.json"),
            ("X_diagnostics", "x1_x7.json"),
        ):
            p = raw_dir / fn
            if p.is_file():
                loaded[key] = json.loads(p.read_text(encoding="utf-8"))
        qa_st = qa_status_dashboard(splits_path=splits) if splits.is_file() else None
        rep = generate_phase4_report(
            out_dir=out_dir, stage=stage, results=loaded, qa_status=qa_st, splits_path=splits
        )
        typer.echo(json.dumps(rep, indent=2))

    @exp_app.command("run-all")
    def cmd_run_all(
        stage: str = typer.Option("dev", "--stage", help="dev | final"),
        out_dir: Path = typer.Option(Path("results/phase4"), "--out-dir"),
        splits: Path = typer.Option(Path("bench/splits.json"), "--splits"),
        frozen_lock: Path = typer.Option(Path("bench/FROZEN.lock"), "--frozen-lock"),
        final_labels: Path = typer.Option(Path("bench/labels/final.jsonl"), "--labels"),
        plan: Path = typer.Option(Path("docs/ANALYSIS_PLAN.md"), "--plan"),
        seed: int = typer.Option(DEFAULT_STATS_SEED, "--seed"),
    ) -> None:
        """Execute Phase 4 pipeline (`dev`: plumbing/sim/E9 audit; `final`: Task F gated)."""
        if stage.lower() == "final":
            try:
                require_final_preconditions(
                    splits_path=splits,
                    frozen_lock_path=frozen_lock,
                    final_labels_path=final_labels,
                    analysis_plan_path=plan,
                )
            except Exception as exc:
                typer.echo(str(exc), err=True)
                raise typer.Exit(code=2) from exc

        dev_dir = out_dir / "dev"
        from repolens.exp.stats import simulate_statistics
        from repolens.exp.swebench_e9 import run_e9_swebench_transfer

        sim = simulate_statistics(
            n_sims=120, n_repos=22, queries_per_repo=8, boot_resamples=300, seed=seed
        )
        _save_json(sim, dev_dir / "simulate_stats.json")
        e9 = run_e9_swebench_transfer(splits_path=splits, max_kloc=350, min_repos=6)
        _save_json(e9, dev_dir / "e9.json")
        qa_st = qa_status_dashboard(splits_path=splits) if splits.is_file() else None
        pre = evaluate_final_preconditions(
            splits_path=splits,
            frozen_lock_path=frozen_lock,
            final_labels_path=final_labels,
            analysis_plan_path=plan,
        )
        _save_json(pre, dev_dir / "preconditions_status.json")
        rep = generate_phase4_report(
            out_dir=out_dir,
            stage=stage,
            results={"E9": e9} if e9 else {},
            qa_status=qa_st,
            splits_path=splits,
        )
        typer.echo(
            json.dumps(
                {"preconditions": pre, "simulation_type1_ok": sim["type1_ok"], "report": rep},
                indent=2,
            )
        )
