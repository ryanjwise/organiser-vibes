"""Widgets for the Routines app."""

from organiser.apps.routines.widgets.active_executions_table import ActiveExecutionsTable
from organiser.apps.routines.widgets.confirm_delete import ConfirmDelete
from organiser.apps.routines.widgets.execution_view import ExecutionView
from organiser.apps.routines.widgets.history_view import HistoryView
from organiser.apps.routines.widgets.routine_form import RoutineForm
from organiser.apps.routines.widgets.routine_table import RoutineTable
from organiser.apps.routines.widgets.task_editor import TaskEditor
from organiser.apps.routines.widgets.task_form import TaskForm

__all__ = [
    "ActiveExecutionsTable",
    "ConfirmDelete",
    "ExecutionView",
    "HistoryView",
    "RoutineForm",
    "RoutineTable",
    "TaskEditor",
    "TaskForm",
]
