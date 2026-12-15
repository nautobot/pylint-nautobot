"""Check for querysets in view code that are not restricted to the requesting user's object permissions.

Nautobot enforces object-level permissions by calling `.restrict(user, action)` on a `RestrictedQuerySet`. The
generic views and viewsets do this for their own `queryset` attribute. Any other query that a view, viewset or UI
component makes, such as `Model.objects.filter(...)`, `Model.objects.get(pk=request.POST[...])` or
`get_object_or_404(Model, ...)`, returns every object in the database unless the code restricts it explicitly.

Related-manager and foreign-key traversal (`instance.children.all()`, `instance.untagged_vlan`) is not detected.
"""

from typing import Optional

from astroid import Uninferable, nodes
from pylint.checkers import BaseChecker
from pylint.checkers.utils import safe_infer

BASE_MODEL_QNAME = "nautobot.core.models.BaseModel"
DJANGO_MODEL_QNAME = "django.db.models.base.Model"

# Classes whose methods handle a request: UI views, REST API views and viewsets, and UI components (panels, tabs,
# buttons) that build the context that a detail view renders.
VIEW_ANCESTORS = frozenset(
    {
        "django.views.generic.base.View",
        "rest_framework.views.APIView",
        "nautobot.core.ui.object_detail.Component",
    }
)

# Manager methods that cannot expose or change existing objects outside the user's permissions: inserts, the always
# empty `none()`, and `JobManager.check_perms()`, which is itself a permission check.
SAFE_MANAGER_METHODS = frozenset({"abulk_create", "acreate", "bulk_create", "check_perms", "create", "none"})

SHORTCUT_FUNCTIONS = frozenset({"get_list_or_404", "get_object_or_404"})

# Methods that return a queryset which Nautobot restricts before using it, as (class qname, method name) pairs.
RESTRICTED_RETURN_HOOKS = frozenset({("nautobot.core.ui.object_detail.ObjectsTablePanel", "get_table_data_queryset")})

_DEFINITE = "nb-unrestricted-queryset"
_POSSIBLE = "nb-possible-unrestricted-queryset"


def _class_qnames(node: nodes.ClassDef) -> set:
    return {node.qname(), *(ancestor.qname() for ancestor in node.ancestors())}


def _classify_model(expression: nodes.NodeNG, uninferable: Optional[str]) -> Optional[str]:
    """Return the message to emit for a query on the model that `expression` refers to, or None for no message.

    A `BaseModel` subclass has a `RestrictedQuerySet`, so a query on it is reported with the definite message. A
    Django model that does not inherit from `BaseModel` (`ContentType`, `Group`) cannot be restricted, so a query on
    it is not reported. When the class cannot be determined, this function returns the caller's `uninferable` value.
    """
    inferred = safe_infer(expression)
    if inferred is None or inferred is Uninferable:
        return uninferable
    if not isinstance(inferred, nodes.ClassDef):
        # An instance, such as a queryset passed to `get_object_or_404`, rather than a model class.
        return None
    qnames = _class_qnames(inferred)
    if BASE_MODEL_QNAME in qnames:
        return _DEFINITE
    if DJANGO_MODEL_QNAME in qnames:
        return None
    return uninferable


def _called_name(node: nodes.Call) -> str:
    if isinstance(node.func, nodes.Attribute):
        return node.func.attrname
    if isinstance(node.func, nodes.Name):
        return node.func.name
    return ""


def _is_restrict_of(node: nodes.Call, name: str) -> bool:
    """Whether `node` is `<name>.restrict(...)` or `restrict_queryset(<name>, ...)`."""
    if isinstance(node.func, nodes.Attribute) and node.func.attrname == "restrict":
        return isinstance(node.func.expr, nodes.Name) and node.func.expr.name == name
    if _called_name(node) == "restrict_queryset" and node.args:
        return isinstance(node.args[0], nodes.Name) and node.args[0].name == name
    return False


class NautobotUnrestrictedQuerySetChecker(BaseChecker):
    """Flag queries in views, viewsets and UI components that are not restricted to the user's permissions."""

    version_specifier = ">=1"

    name = "nautobot-unrestricted-queryset"
    msgs = {
        "W4294": (
            "`%s` is not restricted to the requesting user's object permissions.",
            _DEFINITE,
            "Queries made in a view, viewset or UI component must be restricted with "
            "`.restrict(request.user, <action>)` so that users cannot see or change objects outside their "
            "object-level permissions. Only the view's own `queryset` attribute is restricted automatically. "
            "Pass a restricted queryset, not a model class or manager, to `get_object_or_404()`. When an "
            "unrestricted query is intentional, disable this message on that line with a comment explaining why.",
        ),
        "W4295": (
            "`%s` may not be restricted to the requesting user's object permissions.",
            _POSSIBLE,
            "Reported instead of `nb-unrestricted-queryset` when pylint cannot determine the manager's model, "
            "such as in `model.objects.get(...)` where `model` is a function parameter. Restrict the query, or "
            "disable this message on that line with a comment explaining why the query is safe.",
        ),
    }

    def __init__(self, *args, **kwargs):
        """Initialize the checker."""
        super().__init__(*args, **kwargs)
        self._view_classes = {}

    def visit_attribute(self, node: nodes.Attribute):
        """Check `<Model>.objects.<method>(...)` chains."""
        if node.attrname != "objects":
            return

        methods, outermost = self._manager_chain(node)
        if not methods or methods[0] in SAFE_MANAGER_METHODS or "restrict" in methods:
            return

        function = self._view_function(node)
        if function is None or self._is_restricted_later(outermost, function):
            return

        message = _classify_model(node.expr, uninferable=_POSSIBLE)
        if message:
            self.add_message(message, node=node, args=(node.as_string(),))

    def visit_call(self, node: nodes.Call):
        """Check `get_object_or_404()` and `get_list_or_404()` called with a model class or its bare manager."""
        name = _called_name(node)
        if name not in SHORTCUT_FUNCTIONS:
            return

        if node.args:
            klass = node.args[0]
        else:
            klass = next((keyword.value for keyword in node.keywords or () if keyword.arg == "klass"), None)
        # `visit_attribute` checks a queryset argument. An argument whose type cannot be determined is usually
        # `self.queryset`, which is already restricted, so `_classify_model` returns None for it.
        if not isinstance(klass, (nodes.Name, nodes.Attribute)) or self._view_function(node) is None:
            return

        if isinstance(klass, nodes.Attribute) and klass.attrname == "objects":
            # A bare manager, as in `get_object_or_404(Device.objects, ...)`, is as unrestricted as the model class.
            # `visit_attribute` skips it because no method is called on it, so classify the model it belongs to.
            message = _classify_model(klass.expr, uninferable=_POSSIBLE)
        else:
            message = _classify_model(klass, uninferable=None)
        if message:
            self.add_message(message, node=node, args=(f"{name}({klass.as_string()}, ...)",))

    @staticmethod
    def _manager_chain(node: nodes.Attribute) -> tuple:
        """Return the methods called on the manager, in order, and the outermost expression of the chain.

        For `Device.objects.filter(x).restrict(user).count()` this returns `["filter", "restrict", "count"]` and the
        `....count()` call. Attributes that are never called, as in a bare `Device.objects`, are not returned.
        """
        methods = []
        current = node
        while True:
            parent = current.parent
            if isinstance(parent, nodes.Attribute) and parent.expr is current:
                current = parent
            elif isinstance(parent, nodes.Call) and parent.func is current:
                methods.append(current.attrname)
                current = parent
            else:
                return methods, current

    def _view_function(self, node: nodes.NodeNG) -> Optional[nodes.FunctionDef]:
        """Return the function or method directly enclosing `node`, if it is view code, else None.

        A nested function or lambda is treated as part of the method or function view that it is defined in.
        Expressions in a class body, such as a view's `queryset` attribute, are not view code.
        """
        innermost = scope = node.scope()
        while isinstance(scope, (nodes.FunctionDef, nodes.Lambda)):
            if isinstance(scope.parent, nodes.ClassDef):
                return innermost if self._is_view_class(scope.parent) else None
            if isinstance(scope.parent, nodes.Module):
                return innermost if self._is_function_view(scope) else None
            scope = scope.parent.scope()
        return None

    def _is_view_class(self, node: nodes.ClassDef) -> bool:
        if node not in self._view_classes:
            self._view_classes[node] = bool(_class_qnames(node) & VIEW_ANCESTORS)
        return self._view_classes[node]

    @staticmethod
    def _is_function_view(node: nodes.FunctionDef) -> bool:
        """Whether a module-level function is a view: its first parameter is `request`, or it uses `@api_view`."""
        if node.args.args and node.args.args[0].name == "request":
            return True
        for decorator in node.decorators.nodes if node.decorators else ():
            target = decorator.func if isinstance(decorator, nodes.Call) else decorator
            if getattr(target, "attrname", getattr(target, "name", None)) == "api_view":
                return True
        return False

    @staticmethod
    def _is_restricted_later(outermost: nodes.NodeNG, function: nodes.NodeNG) -> bool:
        """Whether code outside the query's own method chain restricts it.

        This is True in three cases: the query is passed directly to `restrict_queryset()`; the query is assigned to
        a variable `qs`, and a later line in the same function calls `qs.restrict(...)` or `restrict_queryset(qs, ...)`;
        or the query is the return value of a method listed in `RESTRICTED_RETURN_HOOKS`.
        """
        parent = outermost.parent
        if isinstance(parent, nodes.Call) and _called_name(parent) == "restrict_queryset" and parent.args:
            return parent.args[0] is outermost

        if isinstance(parent, nodes.Return) and isinstance(function, nodes.FunctionDef):
            owner = function.parent
            if isinstance(owner, nodes.ClassDef):
                qnames = _class_qnames(owner)
                if any(qname in qnames and method == function.name for qname, method in RESTRICTED_RETURN_HOOKS):
                    return True

        if isinstance(parent, nodes.Assign) and len(parent.targets) == 1:
            target = parent.targets[0]
            if isinstance(target, nodes.AssignName):
                return any(
                    call.lineno > parent.lineno and _is_restrict_of(call, target.name)
                    for call in function.nodes_of_class(nodes.Call)
                )

        return False
