from enum import Enum
import pandera.pandas as pa


class Section(Enum):
    FRAGEBUCH = "Fragebuch"
    WARMUP    = "Warmup"


VALID_CATEGORIES  = {"intro", "bsp", "phon", "lex", "morph"}
VALID_PROMPT_TYPES = {"text", "image", "image+text"}


def get_schema(section: Section) -> pa.DataFrameSchema:
    """
    Return the Pandera validation schema for a given survey section.

    Args:
        section: A Section enum value identifying the survey section.

    Returns:
        A Pandera DataFrameSchema for validating the section's CSV data.

    Raises:
        NotImplementedError: If the schema for the given section is not yet implemented.
        TypeError: If section is not a Section enum value.
    """
    if not isinstance(section, Section):
        raise TypeError(
            f"Expected a Section enum value, got {type(section).__name__}: '{section}'. "
            f"Valid values are: {[s.value for s in Section]}."
        )

    if section == Section.FRAGEBUCH:
        return pa.DataFrameSchema(
            columns={
                "code":              pa.Column(str, unique=True),
                "category":          pa.Column(str, pa.Check.isin(VALID_CATEGORIES)),
                "word":              pa.Column(str),
                "variable":          pa.Column(str),
                "prompt_sursilvan":  pa.Column(str),
                "prompt_sutsilvan":  pa.Column(str),
                "prompt_surmiran":   pa.Column(str),
                "prompt_puter":      pa.Column(str),
                "prompt_vallader":   pa.Column(str),
                "image":             pa.Column(str, nullable=True, required=False),
                "prompt_type":       pa.Column(str, pa.Check.isin(VALID_PROMPT_TYPES)),
                "fallback_question": pa.Column(str, nullable=True, required=False),
                "comment":           pa.Column(str, nullable=True, required=False),
            }
        )

    raise NotImplementedError(
        f"Schema for Section.{section.name} is not yet implemented."
    )

