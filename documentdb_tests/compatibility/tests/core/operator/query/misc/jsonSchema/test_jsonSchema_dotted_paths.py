"""Tests for $jsonSchema dotted property names that cross arrays.

Covers: required, dependencies and properties with dotted names that cross arrays of
documents, arrays two levels deep, arrays of arrays, and numeric parts read as an index
or as a key of the element documents.
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.query.utils.query_test_case import (
    QueryTestCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Dotted Names Across Arrays]: a dotted name in required, dependencies or properties
# collects the values from every array element, and a numeric part reads an index or a key.
JSONSCHEMA_DOTTED_PATH_TESTS: list[QueryTestCase] = [
    QueryTestCase(
        id="required_dotted_name_field_in_some_array_elements",
        filter={"$jsonSchema": {"required": ["orders.sku"]}},
        doc=[
            {"_id": 1, "orders": [{"sku": "x"}, {"qty": 2}]},
            {"_id": 2, "orders": [{"qty": 1}, {"note": "m"}]},
            {"_id": 3, "orders": [7, {"note": "m"}]},
            {"_id": 4, "orders": {"sku": "x", "note": "m"}},
            {"_id": 5, "orders": [], "note": "m"},
            {"_id": 6, "orders": {"qty": {"n": [1, 2]}}},
            {"_id": 7, "orders": {"sku": [4, 5]}},
            {"_id": 8, "orders": {"sku": {"n": 1, "m": 2}}},
        ],
        expected=[
            {"_id": 1, "orders": [{"sku": "x"}, {"qty": 2}]},
            {"_id": 4, "orders": {"sku": "x", "note": "m"}},
            {"_id": 7, "orders": {"sku": [4, 5]}},
            {"_id": 8, "orders": {"sku": {"n": 1, "m": 2}}},
        ],
        msg="Should accept a required dotted name when any element of the array holds the field",
    ),
    QueryTestCase(
        id="required_dotted_name_field_in_no_array_element",
        filter={"$jsonSchema": {"required": ["orders.missing"]}},
        doc=[
            {"_id": 1, "orders": [{"sku": "x"}, {"qty": 2}]},
            {"_id": 2, "orders": [{"qty": 1}, {"note": "m"}]},
            {"_id": 3, "orders": [7, {"note": "m"}]},
            {"_id": 4, "orders": {"sku": "x", "note": "m"}},
            {"_id": 5, "orders": [], "note": "m"},
            {"_id": 6, "orders": {"qty": {"n": [1, 2]}}},
            {"_id": 7, "orders": {"sku": [4, 5]}},
            {"_id": 8, "orders": {"sku": {"n": 1, "m": 2}}},
        ],
        expected=[],
        msg="Should reject a required dotted name when no element of the array holds the field",
    ),
    QueryTestCase(
        id="required_dotted_name_two_arrays_deep",
        filter={"$jsonSchema": {"required": ["orders.lines.sku"]}},
        doc=[
            {"_id": 1, "orders": [{"lines": [{"sku": "x"}, {"qty": 1}]}]},
            {"_id": 2, "orders": [{"lines": [{"qty": 1}]}, {"lines": 7}]},
            {"_id": 3, "orders": [{"lines": {"sku": "x"}}, {"note": "m"}]},
            {"_id": 4, "orders": [{"lines": [[{"sku": "x"}]]}]},
            {"_id": 5, "orders": {"lines": {"sku": "x"}, "note": "m"}},
            {"_id": 6, "orders": {"qty": {"n": [3, 4]}}},
            {"_id": 7, "orders": [{"lines": "s"}, {"note": "m"}]},
        ],
        expected=[
            {"_id": 1, "orders": [{"lines": [{"sku": "x"}, {"qty": 1}]}]},
            {"_id": 3, "orders": [{"lines": {"sku": "x"}}, {"note": "m"}]},
            {"_id": 5, "orders": {"lines": {"sku": "x"}, "note": "m"}},
        ],
        msg="Should accept a required dotted name found in any element two arrays deep",
    ),
    QueryTestCase(
        id="required_dotted_name_through_array_of_arrays",
        filter={"$jsonSchema": {"required": ["orders.lines"]}},
        doc=[
            {"_id": 1, "orders": [[{"lines": 1}], [{"lines": 2}]]},
            {"_id": 2, "orders": [{"lines": 1}, [2]]},
        ],
        expected=[{"_id": 2, "orders": [{"lines": 1}, [2]]}],
        msg="Should not find a required dotted name through documents inside nested arrays",
    ),
    QueryTestCase(
        id="required_dotted_name_numeric_part_then_field",
        filter={"$jsonSchema": {"required": ["orders.0.sku"]}},
        doc=[
            {"_id": 1, "orders": [{"sku": "x"}, 5, [1, 2]]},
            {"_id": 2, "orders": [5, {"sku": "x"}]},
            {"_id": 3, "orders": [], "note": "m"},
            {"_id": 4, "orders": {"0": {"sku": "x"}, "note": "m"}},
            {"_id": 5, "orders": {"1": {"sku": "x"}, "note": "m"}},
        ],
        expected=[
            {"_id": 1, "orders": [{"sku": "x"}, 5, [1, 2]]},
            {"_id": 4, "orders": {"0": {"sku": "x"}, "note": "m"}},
        ],
        msg="Should read a numeric part as an index or a key and then the field",
    ),
    QueryTestCase(
        id="required_dotted_name_numeric_last_part",
        filter={"$jsonSchema": {"required": ["scores.1"]}},
        doc=[
            {"_id": 1, "scores": [10, 20, 30, 40]},
            {"_id": 2, "scores": [10], "note": "m"},
            {"_id": 3, "scores": {"1": "x", "note": "m"}},
            {"_id": 4, "scores": [], "note": "m"},
            {"_id": 5, "scores": [[10], {"k": 1}]},
            {"_id": 6, "scores": [3, [], {"note": "m"}]},
            {"_id": 7, "scores": {"2": "y", "note": "m"}},
            {"_id": 8, "scores": [{"1": "t", "z": 0}]},
            {"_id": 9, "scores": [{"z": 1, "q": "n"}]},
        ],
        expected=[
            {"_id": 1, "scores": [10, 20, 30, 40]},
            {"_id": 3, "scores": {"1": "x", "note": "m"}},
            {"_id": 5, "scores": [[10], {"k": 1}]},
            {"_id": 6, "scores": [3, [], {"note": "m"}]},
            {"_id": 8, "scores": [{"1": "t", "z": 0}]},
        ],
        msg="Should accept a required numeric last part only where the index or key exists",
    ),
    QueryTestCase(
        id="required_dotted_name_numeric_parts_into_nested_array",
        filter={"$jsonSchema": {"required": ["grid.1.0"]}},
        doc=[
            {"_id": 1, "grid": [[5], [6, 7]]},
            {"_id": 2, "grid": [[5], 9]},
            {"_id": 3, "grid": [[5]], "note": "m"},
            {"_id": 4, "grid": [[5], []]},
            {"_id": 5, "grid": [[5], {"0": 6}]},
            {"_id": 6, "grid": {"0": [1]}},
            {"_id": 7, "grid": [{"1": [{"0": "u"}], "h": 1}]},
        ],
        expected=[
            {"_id": 1, "grid": [[5], [6, 7]]},
            {"_id": 5, "grid": [[5], {"0": 6}]},
            {"_id": 7, "grid": [{"1": [{"0": "u"}], "h": 1}]},
        ],
        msg="Should accept two numeric parts only where both resolve",
    ),
    QueryTestCase(
        id="required_dotted_name_field_then_numeric_part",
        filter={"$jsonSchema": {"required": ["meta.tags.1"]}},
        doc=[
            {"_id": 1, "meta": {"tags": ["p", "q", "r", "s"]}},
            {"_id": 2, "meta": {"tags": ["p"]}},
            {"_id": 3, "meta": {"tags": "p", "note": "m"}},
            {"_id": 4, "meta": [{"tags": ["p", "q"]}]},
            {"_id": 5, "meta": {}, "note": "m"},
            {"_id": 6, "meta": [{"tags": "p"}, {"tags": 3}]},
        ],
        expected=[
            {"_id": 1, "meta": {"tags": ["p", "q", "r", "s"]}},
            {"_id": 4, "meta": [{"tags": ["p", "q"]}]},
        ],
        msg="Should accept a field then a numeric part only where the index or key exists",
    ),
    QueryTestCase(
        id="dependencies_dotted_name_through_array_of_documents",
        filter={"$jsonSchema": {"dependencies": {"flag": ["orders.sku"]}}},
        doc=[
            {"_id": 1, "orders": [{"sku": "x"}, {"qty": 2}], "flag": 1},
            {"_id": 2, "orders": [{"qty": 1}, {"note": "m"}], "flag": 1},
            {"_id": 3, "orders": [7, {"note": "m"}], "flag": 1},
            {"_id": 4, "orders": {"sku": "x", "note": "m"}, "flag": 1},
            {"_id": 5, "orders": [], "flag": 1, "note": "m"},
            {"_id": 6, "orders": {"qty": {"n": [1, 2]}}, "flag": 1},
            {"_id": 7, "orders": {"sku": [4, 5]}, "flag": 1},
            {"_id": 8, "orders": {"sku": {"n": 1, "m": 2}}, "flag": 1},
        ],
        expected=[
            {"_id": 1, "orders": [{"sku": "x"}, {"qty": 2}], "flag": 1},
            {"_id": 4, "orders": {"sku": "x", "note": "m"}, "flag": 1},
            {"_id": 7, "orders": {"sku": [4, 5]}, "flag": 1},
            {"_id": 8, "orders": {"sku": {"n": 1, "m": 2}}, "flag": 1},
        ],
        msg="Should require the dependent dotted name in any element of the array",
    ),
    QueryTestCase(
        id="dependencies_dotted_name_two_arrays_deep",
        filter={"$jsonSchema": {"dependencies": {"flag": ["orders.lines.sku"]}}},
        doc=[
            {"_id": 1, "orders": [{"lines": [{"sku": "x"}, {"qty": 1}]}], "flag": 1},
            {"_id": 2, "orders": [{"lines": [{"qty": 1}]}, {"lines": 7}], "flag": 1},
            {"_id": 3, "orders": [{"lines": {"sku": "x"}}, {"note": "m"}], "flag": 1},
            {"_id": 4, "orders": [{"lines": [[{"sku": "x"}]]}], "flag": 1},
            {"_id": 5, "orders": {"lines": {"sku": "x"}, "note": "m"}, "flag": 1},
            {"_id": 6, "orders": {"qty": {"n": [3, 4]}}, "flag": 1},
            {"_id": 7, "orders": [{"lines": "s"}, {"note": "m"}], "flag": 1},
        ],
        expected=[
            {"_id": 1, "orders": [{"lines": [{"sku": "x"}, {"qty": 1}]}], "flag": 1},
            {"_id": 3, "orders": [{"lines": {"sku": "x"}}, {"note": "m"}], "flag": 1},
            {"_id": 5, "orders": {"lines": {"sku": "x"}, "note": "m"}, "flag": 1},
        ],
        msg="Should require the dependent dotted name in any element two arrays deep",
    ),
    QueryTestCase(
        id="dependencies_dotted_name_numeric_part_then_field",
        filter={"$jsonSchema": {"dependencies": {"flag": ["orders.0.sku"]}}},
        doc=[
            {"_id": 1, "orders": [{"sku": "x"}, 5, [1, 2]], "flag": 1},
            {"_id": 2, "orders": [5, {"sku": "x"}], "flag": 1},
            {"_id": 3, "orders": [], "flag": 1, "note": "m"},
            {"_id": 4, "orders": {"0": {"sku": "x"}, "note": "m"}, "flag": 1},
            {"_id": 5, "orders": {"1": {"sku": "x"}, "note": "m"}, "flag": 1},
        ],
        expected=[
            {"_id": 1, "orders": [{"sku": "x"}, 5, [1, 2]], "flag": 1},
            {"_id": 4, "orders": {"0": {"sku": "x"}, "note": "m"}, "flag": 1},
        ],
        msg="Should require the dependent index or key then the field",
    ),
    QueryTestCase(
        id="dependencies_dotted_name_numeric_last_part",
        filter={"$jsonSchema": {"dependencies": {"flag": ["scores.1"]}}},
        doc=[
            {"_id": 1, "scores": [10, 20, 30, 40], "flag": 1},
            {"_id": 2, "scores": [10], "flag": 1, "note": "m"},
            {"_id": 3, "scores": {"1": "x", "note": "m"}, "flag": 1},
            {"_id": 4, "scores": [], "flag": 1, "note": "m"},
            {"_id": 5, "scores": [[10], {"k": 1}], "flag": 1},
            {"_id": 6, "scores": [3, [], {"note": "m"}], "flag": 1},
            {"_id": 7, "scores": {"2": "y", "note": "m"}, "flag": 1},
            {"_id": 8, "scores": [{"1": "t", "z": 0}], "flag": 1},
            {"_id": 9, "scores": [{"z": 1, "q": "n"}], "flag": 1},
        ],
        expected=[
            {"_id": 1, "scores": [10, 20, 30, 40], "flag": 1},
            {"_id": 3, "scores": {"1": "x", "note": "m"}, "flag": 1},
            {"_id": 5, "scores": [[10], {"k": 1}], "flag": 1},
            {"_id": 6, "scores": [3, [], {"note": "m"}], "flag": 1},
            {"_id": 8, "scores": [{"1": "t", "z": 0}], "flag": 1},
        ],
        msg="Should require the dependent numeric last part to exist",
    ),
    QueryTestCase(
        id="dependencies_dotted_name_numeric_parts_into_nested_array",
        filter={"$jsonSchema": {"dependencies": {"flag": ["grid.1.0"]}}},
        doc=[
            {"_id": 1, "grid": [[5], [6, 7]], "flag": 1},
            {"_id": 2, "grid": [[5], 9], "flag": 1},
            {"_id": 3, "grid": [[5]], "flag": 1, "note": "m"},
            {"_id": 4, "grid": [[5], []], "flag": 1},
            {"_id": 5, "grid": [[5], {"0": 6}], "flag": 1},
            {"_id": 6, "grid": {"0": [1]}, "flag": 1},
            {"_id": 7, "grid": [{"1": [{"0": "u"}], "h": 1}], "flag": 1},
        ],
        expected=[
            {"_id": 1, "grid": [[5], [6, 7]], "flag": 1},
            {"_id": 5, "grid": [[5], {"0": 6}], "flag": 1},
            {"_id": 7, "grid": [{"1": [{"0": "u"}], "h": 1}], "flag": 1},
        ],
        msg="Should require the dependent two numeric parts to resolve",
    ),
    QueryTestCase(
        id="dependencies_dotted_name_field_then_numeric_part",
        filter={"$jsonSchema": {"dependencies": {"flag": ["meta.tags.1"]}}},
        doc=[
            {"_id": 1, "meta": {"tags": ["p", "q", "r", "s"]}, "flag": 1},
            {"_id": 2, "meta": {"tags": ["p"]}, "flag": 1},
            {"_id": 3, "meta": {"tags": "p", "note": "m"}, "flag": 1},
            {"_id": 4, "meta": [{"tags": ["p", "q"]}], "flag": 1},
            {"_id": 5, "meta": {}, "flag": 1, "note": "m"},
            {"_id": 6, "meta": [{"tags": "p"}, {"tags": 3}], "flag": 1},
        ],
        expected=[
            {"_id": 1, "meta": {"tags": ["p", "q", "r", "s"]}, "flag": 1},
            {"_id": 4, "meta": [{"tags": ["p", "q"]}], "flag": 1},
        ],
        msg="Should require the dependent field then numeric part to exist",
    ),
    QueryTestCase(
        id="properties_dotted_name_string_through_array_of_documents",
        filter={"$jsonSchema": {"properties": {"orders.sku": {"bsonType": "string"}}}},
        doc=[
            {"_id": 1, "orders": [{"sku": "a"}, {"note": "m"}]},
            {"_id": 2, "orders": [{"sku": 5}, {"note": "m"}]},
            {"_id": 3, "orders": [{"sku": "a"}, {"qty": 1}]},
            {"_id": 4, "orders": [{"sku": "a"}, {"sku": 5}]},
            {"_id": 5, "orders": [{"qty": 1}, {"note": "m"}]},
            {"_id": 6, "orders": [3, {"note": "m"}]},
            {"_id": 7, "orders": [{"sku": []}, {"note": "m"}]},
        ],
        expected=[
            {"_id": 1, "orders": [{"sku": "a"}, {"note": "m"}]},
            {"_id": 3, "orders": [{"sku": "a"}, {"qty": 1}]},
            {"_id": 4, "orders": [{"sku": "a"}, {"sku": 5}]},
            {"_id": 5, "orders": [{"qty": 1}, {"note": "m"}]},
            {"_id": 6, "orders": [3, {"note": "m"}]},
        ],
        msg="Should check the type of every value collected from the array elements",
    ),
    QueryTestCase(
        id="properties_dotted_name_array_types_through_array_of_documents",
        filter={
            "$jsonSchema": {
                "properties": {
                    "orders.sku": {"bsonType": "array"},
                    "orders.qty": {"bsonType": "string"},
                }
            }
        },
        doc=[
            {"_id": 1, "orders": [{"sku": ["a"]}]},
            {"_id": 2, "orders": [{"sku": "a"}, {"note": "m"}]},
            {"_id": 3, "orders": [{"sku": {}}, {"qty": 1}, {"sku": ["b"]}]},
            {"_id": 4, "orders": [3, {"note": "m"}]},
            {"_id": 5, "orders": [{"sku": ["c", "d", "e"]}, {"qty": "z"}]},
            {"_id": 6, "orders": [{"sku": []}, {"qty": 4}]},
            {"_id": 7, "orders": {"sku": {"n": 1, "m": 2}}},
            {"_id": 8, "orders": [{"sku": {"n": 2}}, {"qty": "k"}]},
        ],
        expected=[
            {"_id": 1, "orders": [{"sku": ["a"]}]},
            {"_id": 4, "orders": [3, {"note": "m"}]},
            {"_id": 5, "orders": [{"sku": ["c", "d", "e"]}, {"qty": "z"}]},
        ],
        msg="Should check each dotted name on the values collected from the array elements",
    ),
    QueryTestCase(
        id="properties_dotted_name_string_two_arrays_deep",
        filter={"$jsonSchema": {"properties": {"orders.lines.sku": {"bsonType": "string"}}}},
        doc=[
            {"_id": 1, "orders": [{"lines": [{"sku": "a"}]}]},
            {"_id": 2, "orders": [{"lines": [{"sku": 5}]}]},
            {"_id": 3, "orders": [{"lines": [{"qty": 1}]}, {"lines": [{"sku": "b"}]}]},
            {"_id": 4, "orders": [{"lines": {"sku": "a"}}, {"note": "m"}]},
            {"_id": 5, "orders": [{"lines": []}, {"note": "m"}]},
            {"_id": 6, "orders": {"lines": [{"sku": "a"}, {"sku": 9}]}},
            {"_id": 7, "orders": [{"lines": {}}, {"qty": 1}]},
            {"_id": 8, "orders": [{"lines": {"sku": []}}]},
            {"_id": 9, "orders": {"lines": {"sku": {}}}},
            {"_id": 10, "orders": {"lines": {"sku": [2, 3, 4]}}},
            {"_id": 11, "orders": [{"lines": [{"sku": {"n": 1, "m": 2}}]}]},
        ],
        expected=[
            {"_id": 1, "orders": [{"lines": [{"sku": "a"}]}]},
            {"_id": 3, "orders": [{"lines": [{"qty": 1}]}, {"lines": [{"sku": "b"}]}]},
            {"_id": 4, "orders": [{"lines": {"sku": "a"}}, {"note": "m"}]},
            {"_id": 5, "orders": [{"lines": []}, {"note": "m"}]},
            {"_id": 6, "orders": {"lines": [{"sku": "a"}, {"sku": 9}]}},
            {"_id": 7, "orders": [{"lines": {}}, {"qty": 1}]},
        ],
        msg="Should check the type of every value collected two arrays deep",
    ),
    QueryTestCase(
        id="properties_dotted_name_object_after_array_of_documents",
        filter={"$jsonSchema": {"properties": {"orders.lines": {"bsonType": "object"}}}},
        doc=[
            {"_id": 1, "orders": [{"lines": {"sku": "a"}}, {"note": "m"}]},
            {"_id": 2, "orders": [{"lines": [{"sku": "a"}]}]},
            {"_id": 3, "orders": [{"lines": {}}, {"qty": 1}]},
            {"_id": 4, "orders": [{"lines": 3}, {"note": "m"}]},
        ],
        expected=[
            {"_id": 1, "orders": [{"lines": {"sku": "a"}}, {"note": "m"}]},
            {"_id": 3, "orders": [{"lines": {}}, {"qty": 1}]},
        ],
        msg="Should check the type of document values collected from the array elements",
    ),
    QueryTestCase(
        id="properties_dotted_name_numeric_part_on_array",
        filter={"$jsonSchema": {"properties": {"scores.0": {"bsonType": "number"}}}},
        doc=[
            {"_id": 1, "scores": [1, "a"]},
            {"_id": 2, "scores": ["a", 1]},
            {"_id": 3, "scores": [], "note": "m"},
            {"_id": 4, "scores": [[1], [2]]},
            {"_id": 5, "scores": {"0": 1, "5": "q", "7": 2.5}},
            {"_id": 6, "scores": [{"0": 6, "w": 1}, {"w": 2}]},
            {"_id": 7, "scores": [{"0": "v"}, {"0": "v"}, {"w": 3}]},
        ],
        expected=[
            {"_id": 1, "scores": [1, "a"]},
            {"_id": 3, "scores": [], "note": "m"},
            {"_id": 5, "scores": {"0": 1, "5": "q", "7": 2.5}},
            {"_id": 6, "scores": [{"0": 6, "w": 1}, {"w": 2}]},
        ],
        msg="Should check the type of the value at the index or numeric key",
    ),
    QueryTestCase(
        id="properties_dotted_name_numeric_parts_chain",
        filter={"$jsonSchema": {"properties": {"grid.0.1": {"bsonType": "number"}}}},
        doc=[
            {"_id": 1, "grid": [[3, 4, 5]]},
            {"_id": 2, "grid": [[3, "x"]]},
            {"_id": 3, "grid": [["x"]]},
            {"_id": 4, "grid": {"0": {"1": 5}}},
            {"_id": 5, "grid": [{"1": "y"}, {"note": "m"}]},
            {"_id": 6, "grid": [[3, [8]]]},
            {"_id": 7, "grid": [[{"1": 9.5}, {"r": 1}]]},
            {"_id": 8, "grid": [[{"1": "b", "r": 2}]]},
            {"_id": 9, "grid": [{"0": [{"1": 4}], "r": 3}]},
            {"_id": 10, "grid": [[{"1": 12}]]},
        ],
        expected=[
            {"_id": 1, "grid": [[3, 4, 5]]},
            {"_id": 3, "grid": [["x"]]},
            {"_id": 4, "grid": {"0": {"1": 5}}},
            {"_id": 7, "grid": [[{"1": 9.5}, {"r": 1}]]},
            {"_id": 9, "grid": [{"0": [{"1": 4}], "r": 3}]},
            {"_id": 10, "grid": [[{"1": 12}]]},
        ],
        msg="Should check the type of the value two numeric parts deep",
    ),
    QueryTestCase(
        id="properties_dotted_name_numeric_part_after_collected_field",
        filter={"$jsonSchema": {"properties": {"orders.sku.0": {"bsonType": "string"}}}},
        doc=[
            {"_id": 1, "orders": [{"sku": "a"}, 5, [1, 2]]},
            {"_id": 2, "orders": [5, {"sku": "a"}]},
            {"_id": 3, "orders": [{"sku": 7}, {"note": "m"}]},
            {"_id": 4, "orders": [], "note": "m"},
            {"_id": 5, "orders": {"sku": ["x", 3, 4]}},
            {"_id": 6, "orders": [{"sku": [[1]]}, {"sku": ["y"]}]},
            {"_id": 7, "orders": [{"sku": ["z"]}, {"qty": 2}]},
            {"_id": 8, "orders": [{"sku": {}}, {"k": 1}]},
            {"_id": 9, "orders": [{"sku": [[6, 7], 8]}, {"qty": 1}]},
        ],
        expected=[
            {"_id": 1, "orders": [{"sku": "a"}, 5, [1, 2]]},
            {"_id": 2, "orders": [5, {"sku": "a"}]},
            {"_id": 3, "orders": [{"sku": 7}, {"note": "m"}]},
            {"_id": 4, "orders": [], "note": "m"},
            {"_id": 5, "orders": {"sku": ["x", 3, 4]}},
            {"_id": 6, "orders": [{"sku": [[1]]}, {"sku": ["y"]}]},
            {"_id": 7, "orders": [{"sku": ["z"]}, {"qty": 2}]},
            {"_id": 8, "orders": [{"sku": {}}, {"k": 1}]},
        ],
        msg="Should check the type of the value at the index after the collected field",
    ),
    QueryTestCase(
        id="properties_dotted_name_field_and_index_on_same_array",
        filter={
            "$jsonSchema": {
                "properties": {
                    "meta.tags.label": {"bsonType": "string"},
                    "meta.tags.0": {"bsonType": "object"},
                }
            }
        },
        doc=[
            {"_id": 1, "meta": {"tags": [{"label": "z"}, 8, 9]}},
            {"_id": 2, "meta": {"tags": [9, {"label": "z"}]}},
            {"_id": 3, "meta": {"tags": [{"label": 4}]}},
            {"_id": 4, "meta": {"tags": [], "note": "m"}},
        ],
        expected=[
            {"_id": 1, "meta": {"tags": [{"label": "z"}, 8, 9]}},
            {"_id": 4, "meta": {"tags": [], "note": "m"}},
        ],
        msg="Should check both a collected field and an index of the same array",
    ),
]


@pytest.mark.parametrize("test", pytest_params(JSONSCHEMA_DOTTED_PATH_TESTS))
def test_jsonSchema_dotted_paths(collection, test):
    """Test $jsonSchema dotted property names that cross arrays."""
    collection.insert_many(test.doc)
    result = execute_command(collection, {"find": collection.name, "filter": test.filter})
    assertSuccess(result, test.expected, msg=test.msg, ignore_doc_order=True)
