"""
$mod errors.

Tests that $mod rejects a non-numeric operand (16611).
"""

from datetime import datetime, timezone

import pytest
from bson import MaxKey, ObjectId

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression_with_insert,
)
from documentdb_tests.framework.error_codes import MODULO_NON_NUMERIC_ERROR
from documentdb_tests.framework.parametrize import pytest_params

# Property [Operand Value Classes]: each operand and result value class gives its result type and
# value.
MOD_OPERAND_VALUE_CLASSES_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "string_and_int32_zero_rejected_as_modulo_non_numeric",
        expression={"$mod": ["fge", 0]},
        error_code=MODULO_NON_NUMERIC_ERROR,
        msg=(
            "Should reject string and int32 zero operands, rejected with modulo non numeric with "
            "error 16611"
        ),
    ),
    ExpressionTestCase(
        "string_and_int32_rejected_as_modulo_non_numeric",
        expression={"$mod": ["fge", 1]},
        error_code=MODULO_NON_NUMERIC_ERROR,
        msg=(
            "Should reject string and int32 operands, rejected with modulo non numeric with error"
            " 16611"
        ),
    ),
    ExpressionTestCase(
        "int32_and_string_rejected_as_modulo_non_numeric",
        expression={"$mod": [1, "fge"]},
        error_code=MODULO_NON_NUMERIC_ERROR,
        msg=(
            "Should reject int32 and string operands, rejected with modulo non numeric with error"
            " 16611"
        ),
    ),
    ExpressionTestCase(
        "string_and_string_rejected_as_modulo_non_numeric",
        expression={"$mod": ["fge", "fge"]},
        error_code=MODULO_NON_NUMERIC_ERROR,
        msg=(
            "Should reject string and string operands, rejected with modulo non numeric with "
            "error 16611"
        ),
    ),
    ExpressionTestCase(
        "date_and_int32_rejected_as_modulo_non_numeric",
        expression={"$mod": [datetime(2024, 1, 1, 0, 0, 0, 0, tzinfo=timezone.utc), 1]},
        error_code=MODULO_NON_NUMERIC_ERROR,
        msg=(
            "Should reject date and int32 operands, rejected with modulo non numeric with error "
            "16611"
        ),
    ),
    ExpressionTestCase(
        "objectid_and_int32_rejected_as_modulo_non_numeric",
        expression={"$mod": [ObjectId("000000000000000000000000"), 1]},
        error_code=MODULO_NON_NUMERIC_ERROR,
        msg=(
            "Should reject ObjectId and int32 operands, rejected with modulo non numeric with "
            "error 16611"
        ),
    ),
    ExpressionTestCase(
        "minkey_or_maxkey_and_int32_rejected_as_modulo_non_numeric",
        expression={"$mod": [MaxKey(), 1]},
        error_code=MODULO_NON_NUMERIC_ERROR,
        msg=(
            "Should reject MinKey or MaxKey and int32 operands, rejected with modulo non numeric "
            "with error 16611"
        ),
    ),
]

MOD_ERRORS_TESTS = MOD_OPERAND_VALUE_CLASSES_ERRORS_TESTS


@pytest.mark.parametrize("test", pytest_params(MOD_ERRORS_TESTS))
def test_mod_errors(collection, test):
    """Test $mod errors for literal arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
