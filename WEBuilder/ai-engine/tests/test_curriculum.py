from pathlib import Path

from app.schemas import GenerationMode
from app.training.curriculum import CurriculumConfig, build_curriculum_examples, write_curriculum


def test_curriculum_examples_include_mode_specific_targets():
    rows = build_curriculum_examples(CurriculumConfig(mode=GenerationMode.AGENTIC, train_samples=4, val_samples=1, max_sections=6))
    assert rows
    assert rows[0]["mode"] == "agentic"
    assert "layout" in rows[0]["target"].lower()
    assert "spec" in rows[0]


def test_curriculum_writes_train_and_val_files(tmp_path: Path):
    train_path, val_path = write_curriculum(
        CurriculumConfig(mode=GenerationMode.EFFICIENCY, train_samples=3, val_samples=1, max_sections=5),
        tmp_path,
    )
    assert train_path.exists()
    assert val_path.exists()
