"""Automated LaTeX paper numbers generator & verifier (`repolens.paper`)."""

from repolens.paper.checker import FORBIDDEN_WORDS, check_paper
from repolens.paper.generator import generate_paper_figures, generate_paper_numbers

__all__ = [
    "FORBIDDEN_WORDS",
    "check_paper",
    "generate_paper_figures",
    "generate_paper_numbers",
]
