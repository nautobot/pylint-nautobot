"""Tests for the unrestricted queryset checker."""

from astroid.nodes import Attribute, Call
from pylint.testutils import CheckerTestCase

from pylint_nautobot.unrestricted_queryset import NautobotUnrestrictedQuerySetChecker

from .utils import assert_error_file, assert_good_file, parametrize_error_files, parametrize_good_files


def _find_manager(module_node):
    return next(node for node in module_node.nodes_of_class(Attribute) if node.attrname == "objects")


def _find_shortcut_call(module_node):
    return next(
        node for node in module_node.nodes_of_class(Call) if getattr(node.func, "name", None) == "get_object_or_404"
    )


def _manager_error(line, col_offset, receiver, msg_id="nb-unrestricted-queryset", versions=">=2"):
    return {
        "versions": versions,
        "msg_id": msg_id,
        "line": line,
        "end_line": line,
        "col_offset": col_offset,
        "end_col_offset": col_offset + len(f"{receiver}.objects"),
        "node": _find_manager,
        "args": (f"{receiver}.objects",),
    }


_EXPECTED_ERRORS = {
    "api_get_queryset": _manager_error(7, 15, "Device"),
    "function_view": _manager_error(6, 34, "Device"),
    "get_object_or_404": {
        "versions": ">=2",
        "msg_id": "nb-unrestricted-queryset",
        "line": 8,
        "end_line": 8,
        "col_offset": 15,
        "end_col_offset": 47,
        "node": _find_shortcut_call,
        "args": ("get_object_or_404(Device, ...)",),
    },
    "get_object_or_404_manager": {
        "versions": ">=2",
        "msg_id": "nb-unrestricted-queryset",
        "line": 8,
        "end_line": 8,
        "col_offset": 15,
        "end_col_offset": 55,
        "node": _find_shortcut_call,
        "args": ("get_object_or_404(Device.objects, ...)",),
    },
    "nested_function": _manager_error(8, 19, "Device"),
    "panel": _manager_error(7, 33, "Device", versions=">=2.4"),
    "possible_model_parameter": _manager_error(6, 15, "model", msg_id="nb-possible-unrestricted-queryset"),
    "ui_view_lookup": _manager_error(7, 17, "Status"),
    "ui_viewset_bulk_update": _manager_error(7, 8, "Device"),
}


class TestUnrestrictedQuerySetChecker(CheckerTestCase):
    """Test the unrestricted queryset checker."""

    CHECKER_CLASS = NautobotUnrestrictedQuerySetChecker

    @parametrize_error_files(__file__, _EXPECTED_ERRORS)
    def test_error(self, filename, expected_error):
        assert_error_file(self, filename, expected_error)

    @parametrize_good_files(__file__, versions={"table_data_queryset": ">=3.2"})
    def test_good(self, filename):
        assert_good_file(self, filename)
