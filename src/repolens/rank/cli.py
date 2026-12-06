"""Typer CLI commands for `repolens rank`."""

from __future__ import annotations

import json
from pathlib import Path

import typer

_DEFAULT_RANK_SEED = 20260101


def register_rank_commands(rank_app: typer.Typer) -> None:
    """Register `repolens rank dataset|train|predict` subcommands."""

    @rank_app.command("dataset")
    def cmd_dataset(
        questions: Path = typer.Option(..., "--questions", help="Questions file or dir."),
        qrels: Path = typer.Option(..., "--qrels", help="TREC qrels or JSONL labels path."),
        dbs: Path = typer.Option(Path("bench/dbs"), "--dbs", help="Directory of indexed repo DBs."),
        out: Path = typer.Option(Path("results/phase4/datasets/trainval.json"), "--out"),
        splits: Path = typer.Option(Path("bench/splits.json"), "--splits"),
        edge_view: str = typer.Option("native", "--edge-view"),
        pool_mode: str = typer.Option("primary", "--pool-mode"),
        features_dir: Path | None = typer.Option(None, "--features"),
        include_dense_pool: bool = typer.Option(False, "--dense-pool/--no-dense-pool"),
        dense_model: str = typer.Option("intfloat/e5-small-v2", "--dense-model"),
        allowed_splits: str = typer.Option("trainval", "--splits-filter"),
        weak: bool = typer.Option(False, "--weak/--no-weak"),
        final: bool = typer.Option(False, "--final"),
        source_tag: str = typer.Option("pilot", "--source-tag"),
    ) -> None:
        from repolens.rank.dataset import build_rank_dataset

        splits_tuple = tuple(s.strip() for s in allowed_splits.split(",") if s.strip())
        ds = build_rank_dataset(
            questions_path=questions,
            qrels_path=qrels,
            dbs_dir=dbs,
            splits_path=splits,
            edge_view=edge_view,
            pool_mode=pool_mode,
            preextracted_features_path=features_dir,
            include_dense_pool=include_dense_pool,
            dense_model_id=dense_model,
            allowed_splits=splits_tuple,
            weak=weak,
            final=final,
            source_tag=source_tag,
        )
        saved = ds.save(out)
        typer.echo(json.dumps({**ds.metadata, "dataset_hash": ds.dataset_hash, "out": str(saved)}, indent=2))

    @rank_app.command("train")
    def cmd_train(
        dataset_path: Path = typer.Option(..., "--dataset", help="Built RankDataset JSON path."),
        system: str = typer.Option("B7", "--system", help="B6, B7, B6d, B8, or subset."),
        learner: str = typer.Option(
            "auto", "--learner", help="auto (O10 inner-CV winner), lr, lgbm_gbdt, lgbm_ranker, lgbm_reg"
        ),
        out_model: Path = typer.Option(Path("results/phase4/models/b7.json"), "--out-model"),
        seed: int = typer.Option(_DEFAULT_RANK_SEED, "--seed"),
        normalized: bool = typer.Option(False, "--normalized/--raw"),
        cache_dir: Path | None = typer.Option(Path("results/phase4/cache"), "--cache-dir"),
    ) -> None:
        from repolens.rank.cv import (
            fit_final_trainval_model,
            run_nested_cv,
            select_primary_learner,
        )
        from repolens.rank.dataset import RankDataset
        from repolens.rank.families import features_for_system
        from repolens.rank.learners import ALL_LEARNERS

        ds = RankDataset.load(dataset_path)
        chosen_learner = learner.lower()
        selection_info = None
        if chosen_learner == "auto":
            cv6 = run_nested_cv(ds, system="B6", normalized=normalized, seed=seed, cache_dir=cache_dir)
            cv7 = run_nested_cv(ds, system="B7", normalized=normalized, seed=seed, cache_dir=cache_dir)
            selection_info = select_primary_learner(cv6, cv7)
            chosen_learner = str(selection_info["primary_learner"])
        elif chosen_learner not in ALL_LEARNERS:
            raise typer.BadParameter(f"Unknown learner '{learner}'; expected auto or {ALL_LEARNERS}")

        model, fit_info = fit_final_trainval_model(
            ds,
            system=system,
            learner=chosen_learner,
            normalized=normalized,
            seed=seed,
        )
        saved = model.save(out_model)
        payload = {
            "saved_model": str(saved),
            "system": system,
            "learner": chosen_learner,
            "features_count": len(features_for_system(system, normalized=normalized)),
            "fit_info": fit_info,
            "selection_info": selection_info,
        }
        typer.echo(json.dumps(payload, indent=2))

    @rank_app.command("predict")
    def cmd_predict(
        model_path: Path = typer.Option(..., "--model", help="Saved TrainedRanker JSON."),
        db: Path = typer.Option(..., "--db", help="Path to repolens.db or directory containing it."),
        query: str = typer.Option(..., "--query", help="Natural-language or symbol query."),
        query_id: str = typer.Option("q0", "--qid"),
        edge_view: str = typer.Option("native", "--edge-view"),
        top_k: int = typer.Option(10, "--top-k"),
        explain: bool = typer.Option(False, "--explain/--no-explain"),
    ) -> None:
        from repolens.rank.cv import score_repo_queries_with_ranker
        from repolens.rank.learners import TrainedRanker

        db_file = db / "repolens.db" if db.is_dir() else db
        model = TrainedRanker.load(model_path)
        res = score_repo_queries_with_ranker(
            db_file,
            model,
            [(query_id, query)],
            edge_view=edge_view,
            top_k=top_k,
            explain=explain,
        )
        typer.echo(
            json.dumps(
                {
                    "system": model.system,
                    "learner": model.learner,
                    "model_hash": model.model_hash(),
                    "query": query,
                    "hits": res[0]["hits"] if res else [],
                },
                indent=2,
            )
        )
