from hypothesis import given, strategies as st
import pytest

from tasksforge.core.exceptions import InvalidTransitionError
from tasksforge.core.states import (
    TERMINAL_STATUS,
    TRANSITIONS,
    JobState,
    validate_transitions,
)


states = st.sampled_from(JobState)


@given(old=states, new=states)
def test_transition_allowed_iff_in_table(old, new):
    if new in TRANSITIONS[old]:
        validate_transitions(old, new)
    else:
        with pytest.raises(InvalidTransitionError):
            validate_transitions(old, new)


@pytest.mark.parametrize("state", TERMINAL_STATUS)
def test_terminnal_states_have_no_exit(state):
    assert TRANSITIONS[state] == frozenset()
