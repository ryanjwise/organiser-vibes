"""Tests for the shared mixins."""

import pytest

from organiser.core.mixins import VimNavigationMixin


class TestVimNavigationMixin:
    """Test VimNavigationMixin."""

    def test_vim_bindings_exist(self):
        """Test that VIM_BINDINGS is defined."""
        assert hasattr(VimNavigationMixin, "VIM_BINDINGS")
        assert len(VimNavigationMixin.VIM_BINDINGS) == 4

    def test_vim_bindings_keys(self):
        """Test that vim bindings have correct keys."""
        keys = [b.key for b in VimNavigationMixin.VIM_BINDINGS]
        assert "j" in keys
        assert "k" in keys
        assert "g" in keys
        assert "G" in keys

    def test_vim_bindings_hidden(self):
        """Test that vim bindings are hidden from footer."""
        for binding in VimNavigationMixin.VIM_BINDINGS:
            assert binding.show is False, f"Binding {binding.key} should be hidden"

    def test_vim_bindings_actions(self):
        """Test that vim bindings have correct actions."""
        actions = {b.key: b.action for b in VimNavigationMixin.VIM_BINDINGS}
        assert actions["j"] == "move_down"
        assert actions["k"] == "move_up"
        assert actions["g"] == "move_top"
        assert actions["G"] == "move_bottom"

    def test_mixin_requires_implementation(self):
        """Test that mixin raises error if _get_navigation_table not implemented."""
        class BadApp(VimNavigationMixin):
            pass

        app = BadApp()
        with pytest.raises(NotImplementedError):
            app._get_navigation_table()

    def test_mixin_action_methods_exist(self):
        """Test that mixin provides action methods."""
        assert hasattr(VimNavigationMixin, "action_move_down")
        assert hasattr(VimNavigationMixin, "action_move_up")
        assert hasattr(VimNavigationMixin, "action_move_top")
        assert hasattr(VimNavigationMixin, "action_move_bottom")
