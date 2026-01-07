"""Tests for the shared ConfirmDelete widget."""

import pytest

from organiser.core.widgets import ConfirmDelete


class TestConfirmDeleteInit:
    """Test ConfirmDelete initialization."""

    def test_basic_init(self):
        """Test basic initialization with required parameters."""
        dialog = ConfirmDelete(item_name="Test Item")
        assert dialog.item_name == "Test Item"
        assert dialog.item_type == "item"
        assert dialog.warning is None

    def test_init_with_item_type(self):
        """Test initialization with custom item type."""
        dialog = ConfirmDelete(item_name="My Todo", item_type="todo")
        assert dialog.item_name == "My Todo"
        assert dialog.item_type == "todo"

    def test_init_with_warning(self):
        """Test initialization with warning message."""
        dialog = ConfirmDelete(
            item_name="Test Feed",
            item_type="feed",
            warning="This will delete 5 items."
        )
        assert dialog.item_name == "Test Feed"
        assert dialog.item_type == "feed"
        assert dialog.warning == "This will delete 5 items."

    def test_init_with_widget_params(self):
        """Test initialization with widget name and id."""
        dialog = ConfirmDelete(
            item_name="Test",
            name="test_dialog",
            id="test-id"
        )
        assert dialog.item_name == "Test"
        assert dialog.name == "test_dialog"
        assert dialog.id == "test-id"


class TestConfirmDeleteBindings:
    """Test ConfirmDelete keyboard bindings."""

    def test_has_escape_binding(self):
        """Test that Escape binding exists for cancel."""
        dialog = ConfirmDelete(item_name="Test")
        binding_keys = [b.key for b in dialog.BINDINGS]
        assert "escape" in binding_keys

    def test_has_y_n_bindings(self):
        """Test that y/n bindings exist for quick confirm/cancel."""
        dialog = ConfirmDelete(item_name="Test")
        binding_keys = [b.key for b in dialog.BINDINGS]
        assert "y" in binding_keys, "y binding should exist for confirm"
        assert "n" in binding_keys, "n binding should exist for cancel"

    def test_has_q_binding(self):
        """Test that q binding exists for quit/cancel."""
        dialog = ConfirmDelete(item_name="Test")
        binding_keys = [b.key for b in dialog.BINDINGS]
        assert "q" in binding_keys

    def test_no_enter_binding(self):
        """Test that Enter binding is NOT present (conflicts with button focus)."""
        dialog = ConfirmDelete(item_name="Test")
        binding_keys = [b.key for b in dialog.BINDINGS]
        # Enter binding removed because it conflicts with button activation
        assert "enter" not in binding_keys

    def test_bindings_have_priority(self):
        """Test that all bindings have priority=True for modal."""
        dialog = ConfirmDelete(item_name="Test")
        for binding in dialog.BINDINGS:
            assert binding.priority is True, f"Binding {binding.key} should have priority=True"
