"""
$maxN errors.

Tests that $maxN rejects a double n that is NaN, infinite or beyond the 64-bit integer
range (31109), an argument that is not an object (5787900), an unknown argument field
(5787901), a non-numeric or null n (5787902), a non-integral n, including Decimal128
NaN, infinities and values beyond the 64-bit range (5787903), an argument without n
(5787906), an argument without input (5787907), an n smaller than 1, negative zero
included (5787908) and an input that is not an array (5788200).
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.n_array_utils import (
    build_n_errors_tests,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression_with_insert,
)
from documentdb_tests.framework.error_codes import N_ARRAY_EXPR_NON_OBJECT_ARG_MAXN_MINN_ERROR
from documentdb_tests.framework.parametrize import pytest_params

MAXN_ERRORS_TESTS = build_n_errors_tests("maxN", N_ARRAY_EXPR_NON_OBJECT_ARG_MAXN_MINN_ERROR)


@pytest.mark.parametrize("test", pytest_params(MAXN_ERRORS_TESTS))
def test_maxN_errors(collection, test):
    """Test $maxN errors for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
