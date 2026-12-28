# Copyright (C) 2024 Rishit Chaudhary, Christian Ledermann
#
# This library is free software; you can redistribute it and/or modify it under
# the terms of the GNU Lesser General Public License as published by the Free
# Software Foundation; either version 2.1 of the License, or (at your option)
# any later version.
#
# This library is distributed in the hope that it will be useful, but WITHOUT
# ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS
# FOR A PARTICULAR PURPOSE.  See the GNU Lesser General Public License for more
# details.
#
# You should have received a copy of the GNU Lesser General Public License
# along with this library; if not, write to the Free Software Foundation, Inc.,
# 51 Franklin Street, Fifth Floor, Boston, MA  02110-1301 USA
"""Test the helper functions edge cases."""

from collections.abc import Callable
from datetime import date
from enum import Enum
from unittest.mock import ANY
from unittest.mock import Mock
from unittest.mock import patch

import pytest

from fastkml import config
from fastkml import links
from fastkml import views
from fastkml.base import _XMLObject
from fastkml.containers import Document
from fastkml.enums import AltitudeMode
from fastkml.enums import DataType
from fastkml.enums import RefreshMode
from fastkml.enums import Verbosity
from fastkml.exceptions import KMLParseError
from fastkml.helpers import _get_boolean_value
from fastkml.helpers import attribute_enum_kwarg
from fastkml.helpers import attribute_float_kwarg
from fastkml.helpers import coords_subelement_list
from fastkml.helpers import datetime_subelement
from fastkml.helpers import datetime_subelement_kwarg
from fastkml.helpers import datetime_subelement_list
from fastkml.helpers import datetime_subelement_list_kwarg
from fastkml.helpers import get_ns
from fastkml.helpers import get_value
from fastkml.helpers import handle_error
from fastkml.helpers import node_text
from fastkml.helpers import node_text_kwarg
from fastkml.helpers import subelement_bool_kwarg
from fastkml.helpers import subelement_enum_kwarg
from fastkml.helpers import subelement_float_kwarg
from fastkml.helpers import subelement_int_kwarg
from fastkml.helpers import subelement_text_kwarg
from fastkml.helpers import text_attribute
from fastkml.helpers import text_subelement_kml
from fastkml.helpers import text_subelement_list
from fastkml.helpers import xml_subelement
from fastkml.helpers import xml_subelement_kwarg
from fastkml.helpers import xml_subelement_list
from fastkml.helpers import xml_subelement_list_kwarg_ordered
from fastkml.helpers import xml_subelement_list_multi_ns_kwarg
from fastkml.network_link_control import Create
from fastkml.styles import HotSpot
from fastkml.times import KmlDateTime
from fastkml.times import TimeStamp
from tests.base import StdLibrary


class Node:
    text: str


class Color(Enum):
    RED = 1


class TestStdLibrary(StdLibrary):
    """Test with the standard library."""

    def test_subelement_int_kwarg(self) -> None:
        node = Node()
        node.text = ""
        element = Mock()
        element.find.return_value = node
        res = subelement_int_kwarg(
            element=element,
            ns="ns",
            name_spaces={"name": "uri"},
            node_name="node",
            kwarg="kwarg",
            classes=(int,),
            strict=False,
        )
        assert res == {}

    def test_subelement_float_kwarg(self) -> None:
        node = Node()
        node.text = ""
        element = Mock()
        element.find.return_value = node
        res = subelement_float_kwarg(
            element=element,
            ns="ns",
            name_spaces={"name": "uri"},
            node_name="node",
            kwarg="kwarg",
            classes=(float,),
            strict=False,
        )
        assert res == {}

    @patch("fastkml.helpers.handle_error")
    def test_attribute_float_kwarg(
        self,
        mock_handle_error: Callable[..., None],
    ) -> None:
        element = Mock()
        element.get.return_value = "abcd"

        res = attribute_float_kwarg(
            element=element,
            ns="ns",
            name_spaces={"name": "uri"},
            node_name="node",
            kwarg="a",
            classes=(float,),
            strict=True,
        )

        assert res == {}
        mock_handle_error.assert_called_once_with(  # type: ignore[attr-defined]
            error=ANY,
            strict=True,
            element=element,
            node=element,
            expected="Float",
        )

    def test_subelement_enum_kwarg(self) -> None:
        node = Node()
        node.text = ""
        element = Mock()
        element.find.return_value = node

        res = subelement_enum_kwarg(
            element=element,
            ns="ns",
            name_spaces={"name": "uri"},
            node_name="node",
            kwarg="a",
            classes=(Color,),
            strict=True,
        )

        assert res == {}
        element.find.assert_called_once_with("nsnode")

    def test_attribute_enum_kwarg(self) -> None:
        element = Mock()
        element.get.return_value = None

        res = attribute_enum_kwarg(
            element=element,
            ns="ns",
            name_spaces={"name": "uri"},
            node_name="node",
            kwarg="a",
            classes=(Color,),
            strict=True,
        )

        assert res == {}
        element.get.assert_called_once_with("nsnode")

    def test_subelement_bool_kwarg(self) -> None:
        node = Node()
        node.text = ""
        element = Mock()
        element.find.return_value = node
        res = subelement_bool_kwarg(
            element=element,
            ns="ns",
            name_spaces={"name": "uri"},
            node_name="node",
            kwarg="a",
            classes=(bool,),
            strict=True,
        )

        assert res == {}
        element.find.assert_called_once_with("nsnode")

    def test_get_boolean_value_lax_ignores_case(self) -> None:
        """
        Read booleans in any letter case in lax mode.

        In lax mode, KML written by other tools must have booleans such as
        visibility read whatever the letter case ('True' means true).
        """
        assert _get_boolean_value(text="True", strict=False) is True

    def test_get_boolean_value_strict_rejects_other_numbers(self) -> None:
        """
        Reject invalid booleans in strict mode.

        Strict parsing rejects values other than 0, 1, true and false, so users
        validating KML are not silently given a boolean for invalid input.
        """
        with pytest.raises(
            ValueError,
            match="Value 2 is not a valid value for Boolean",
        ):
            _get_boolean_value(text="2", strict=True)

    def test_attribute_enum_kwarg_uri_qualified_value(self) -> None:
        """
        Load namespace-qualified SimpleField types.

        A SimpleField type with a namespace qualifier must give the underlying data
        type, or users with qualified types cannot load their schema in strict mode.
        Source: docs/HISTORY.md.
        """
        element = Mock()
        element.get.return_value = "http://www.w3.org/2001/XMLSchema:string"

        res = attribute_enum_kwarg(
            element=element,
            ns="ns",
            name_spaces={"name": "uri"},
            node_name="node",
            kwarg="a",
            classes=(DataType,),
            strict=True,
        )

        assert res == {"a": DataType.string}

    def test_attribute_float_kwarg_missing_attribute(self) -> None:
        """
        Parse documents omitting optional x/y attributes.

        The x/y attributes of hotSpot and overlay vectors are optional; a document
        omitting them must still parse, not crash.
        """
        element = Mock()
        element.get.return_value = None

        res = attribute_float_kwarg(
            element=element,
            ns="ns",
            name_spaces={"name": "uri"},
            node_name="node",
            kwarg="a",
            classes=(float,),
            strict=True,
        )

        assert res == {}
        element.get.assert_called_once_with("nsnode")

    def test_datetime_subelement_uses_kml_namespace_in_gx_parent(self) -> None:
        """
        Keep feature times recognisable to KML readers.

        Times inside a gx TimeStamp or TimeSpan must be written as KML elements, or
        KML readers will not recognise the feature's time.
        """
        time_stamp = TimeStamp(
            ns=config.NAME_SPACES["gx"],
            timestamp=KmlDateTime(date(2010, 5, 28)),
        )

        element = time_stamp.etree_element()

        assert element.findtext(f"{config.NAME_SPACES['kml']}when") == "2010-05-28"

    def test_datetime_subelement_list_kwarg_skips_empty_node(self) -> None:
        """
        Keep the timestamps that follow an empty one.

        An empty <when> in a gx:Track is skipped; users loading such KML must not
        lose the timestamps that follow it.
        """
        element = config.etree.fromstring(
            "<Track><when></when><when>2020-01-02</when></Track>",
        )

        res = datetime_subelement_list_kwarg(
            element=element,
            ns="",
            name_spaces={},
            node_name="when",
            kwarg="whens",
            classes=(KmlDateTime,),
            strict=True,
        )

        assert res == {"whens": [KmlDateTime.parse("2020-01-02")]}

    def test_datetime_subelement_list_kwarg_strips_whitespace(self) -> None:
        element = config.etree.fromstring(
            "<Track><when> </when><when>\n  2020-01-02\n  </when></Track>",
        )

        res = datetime_subelement_list_kwarg(
            element=element,
            ns="",
            name_spaces={},
            node_name="when",
            kwarg="whens",
            classes=(KmlDateTime,),
            strict=True,
        )

        assert res == {"whens": [KmlDateTime.parse("2020-01-02")]}

    def test_enum_subelement_without_namespace(self) -> None:
        """
        Keep enum settings readable without a namespace.

        An object without a namespace must keep the plain KML tag names for enum
        settings (refreshMode), or readers of the file silently lose those settings.
        """
        link = links.Link(ns="", refresh_mode=RefreshMode.on_interval)

        assert link.etree_element()[0].tag == "refreshMode"

    def test_float_attribute_terse_omits_default_value(self) -> None:
        """
        Keep terse documents free of default values.

        Terse output leaves out values equal to the default, so users asking for
        compact documents do not get redundant hotSpot coordinates.
        """
        hot_spot = HotSpot(x=0.5, y=0.5)

        xml = hot_spot.to_string(verbosity=Verbosity.terse)

        assert "0.5" not in xml

    def test_get_ns_prefix_missing_from_name_spaces(self) -> None:
        """
        Write unmapped elements unqualified.

        Without a URI for an element's namespace prefix the element is written
        unqualified, never with 'None' or placeholder text in its tag name.
        Source: fastkml/helpers.py.
        """
        obj = _XMLObject()
        del obj.name_spaces["gx"]

        assert get_ns(obj, AltitudeMode.clamp_to_sea_floor) == ""

    def test_handle_error_message_quotes_non_ascii_xml(self) -> None:
        """
        Help users find the bad data in their file.

        A parse error quotes the offending node and its enclosing element as readable
        XML, non-ASCII text intact, so users can find the bad data in their file.
        """
        element = config.etree.Element("Placemark")
        node = config.etree.SubElement(element, "name")
        node.text = "Zürich"

        with pytest.raises(KMLParseError) as exc_info:
            handle_error(
                error=ValueError("bad value"),
                strict=True,
                element=element,
                node=node,
                expected="String",
            )

        assert str(exc_info.value).startswith(
            "Error parsing '<name>Zürich</name>' "
            "in '<Placemark><name>Zürich</name></Placemark>'; ",
        )

    def test_node_text_verbose_writes_default(self) -> None:
        """
        State unset defaults in verbose output.

        Verbose output writes the registered default of an unset text value, so
        consumers of the KML see it explicitly.
        Source: fastkml/helpers.py get_value docstring.
        """
        element = config.etree.Element("node")

        node_text(
            Mock(value=None),
            element=element,
            attr_name="value",
            node_name="node",
            precision=None,
            verbosity=Verbosity.verbose,
            default="fallback",
        )

        assert element.text == "fallback"

    def test_node_text_kwarg_empty_element(self) -> None:
        """
        Read documents containing empty text elements.

        An empty element such as <styleUrl/> or <Snippet/> must not crash the
        reading of a KML document; the value is left unset.
        """
        element = Mock()
        element.text = None

        res = node_text_kwarg(
            element=element,
            ns="ns",
            name_spaces={"name": "uri"},
            node_name="node",
            kwarg="a",
            classes=(str,),
            strict=True,
        )

        assert res == {}

    def test_subelement_enum_kwarg_empty_element(self) -> None:
        """
        Load documents containing empty enum elements.

        An empty enum element such as <altitudeMode/> must be left unset, otherwise
        the user cannot read the document at all.
        """
        element = config.etree.fromstring("<parent><node/></parent>")

        res = subelement_enum_kwarg(
            element=element,
            ns="",
            name_spaces={},
            node_name="node",
            kwarg="a",
            classes=(Color,),
            strict=True,
        )

        assert res == {}

    def test_subelement_int_kwarg_empty_element(self) -> None:
        """
        Load documents containing empty integer elements.

        A KML document with an empty integer element must still load, leaving the
        value unset, instead of crashing for the user parsing it.
        """
        element = config.etree.Element("parent")
        config.etree.SubElement(element, "nsnode")

        res = subelement_int_kwarg(
            element=element,
            ns="ns",
            name_spaces={"name": "uri"},
            node_name="node",
            kwarg="kwarg",
            classes=(int,),
            strict=True,
        )

        assert res == {}

    def test_subelement_text_kwarg_whitespace_only(self) -> None:
        """
        Treat a whitespace-only child element as not set.

        A child element holding only whitespace counts as not set: users parsing such
        a file must not get an empty-string value on the object.
        """
        node = Node()
        node.text = "   "
        element = Mock()
        element.find.return_value = node

        res = subelement_text_kwarg(
            element=element,
            ns="ns",
            name_spaces={"name": "uri"},
            node_name="node",
            kwarg="a",
            classes=(str,),
            strict=True,
        )

        assert res == {}
        element.find.assert_called_once_with("nsnode")

    def test_text_attribute_verbose_writes_default(self) -> None:
        """
        Keep registered attribute defaults in verbose output.

        Verbose output writes an attribute's registered default when it is unset, or
        users who register a text attribute with a default silently lose it.
        """
        element = Mock()

        text_attribute(
            # pyrefly: ignore[bad-argument-type]
            Node(),  # ty: ignore[invalid-argument-type]
            element=element,
            attr_name="name",
            node_name="name",
            precision=None,
            verbosity=Verbosity.verbose,
            default="unnamed",
        )

        element.set.assert_called_once_with("name", "unnamed")

    def test_text_subelement_kml_terse_omits_default(self) -> None:
        """
        Leave default values out of terse KML.

        Users asking for terse KML must not get elements whose value equals the
        registered default.
        """
        obj = Mock(display_name="default")
        element = config.etree.Element("parent")

        text_subelement_kml(
            obj,
            element=element,
            attr_name="display_name",
            node_name="displayName",
            precision=None,
            verbosity=Verbosity.terse,
            default="default",
        )

        assert len(element) == 0

    def test_xml_subelement_missing_attribute(self) -> None:
        """
        Serialize objects lacking a registered child.

        Users can register extra child elements on KML classes; an object without
        that child must still serialize, omitting it, rather than crash.
        Source: docs/working_with_kml.md.
        """
        element = config.etree.Element("parent")

        xml_subelement(
            # pyrefly: ignore[bad-argument-type]
            Node(),  # ty: ignore[invalid-argument-type]
            element=element,
            attr_name="style",
            node_name="Style",
            precision=None,
            verbosity=Verbosity.normal,
            default=None,
        )

        assert len(element) == 0

    def test_xml_subelement_kwarg_passes_name_spaces_to_subelement(self) -> None:
        """
        Keep the contents of nested objects in KML 2.1.

        Users reading KML with a non-default namespace (KML 2.1) must get the
        contents of nested objects such as LookAt, not silently empty ones.
        """
        ns = "{http://earth.google.com/kml/2.1}"
        element = config.etree.fromstring(
            '<Placemark xmlns="http://earth.google.com/kml/2.1">'
            "<LookAt><longitude>10</longitude></LookAt></Placemark>",
        )

        res = xml_subelement_kwarg(
            element=element,
            ns=ns,
            name_spaces={"kml": ns},
            node_name="LookAt",
            kwarg="view",
            classes=(views.LookAt,),
            strict=True,
        )

        assert res["view"].longitude == 10

    def test_xml_subelement_list_kwarg_keeps_custom_name_spaces(self) -> None:
        """
        Keep nested placemarks in KML 2.1 documents.

        Users reading KML with a non-default namespace (KML 2.1) must get nested
        features too, or placemarks inside folders are silently lost.
        """
        doc = Document.from_string(
            '<Document xmlns="http://earth.google.com/kml/2.1">'
            "<Folder><Placemark/></Folder></Document>",
            name_spaces={"kml": "{http://earth.google.com/kml/2.1}"},
            strict=False,
        )

        assert len(doc.features[0].features) == 1

    def test_xml_subelement_list_kwarg_falls_back_to_no_namespace(self) -> None:
        """
        Load features written without a namespace.

        KML written without a namespace must still load its features, otherwise they
        are silently dropped for the user.
        """
        doc = Document.from_string(
            "<Document><Placemark/></Document>",
            ns="",
            strict=False,
        )

        assert len(doc.features) == 1

    def test_attribute_enum_kwarg_invalid_value_error_message(self) -> None:
        """No business rule could be found for this behaviour."""
        element = config.etree.Element("test")
        element.set("nsnode", "invalid")

        with pytest.raises(KMLParseError, match=r"expected: Enum\. "):
            attribute_enum_kwarg(
                element=element,
                ns="ns",
                name_spaces={"name": "uri"},
                node_name="node",
                kwarg="a",
                classes=(Color,),
                strict=True,
            )

    def test_coords_subelement_list_verbose_writes_default(self) -> None:
        """No business rule could be found for this behaviour."""
        obj = Mock(ns="", angles=None)
        element = config.etree.Element("Track")

        coords_subelement_list(
            obj,
            element=element,
            attr_name="angles",
            node_name="angles",
            precision=None,
            verbosity=Verbosity.verbose,
            # pyrefly: ignore[bad-argument-type]
            default=((0.0, 0.0, 0.0),),  # ty: ignore[invalid-argument-type]
        )

        assert [child.text for child in element] == ["0.0 0.0 0.0"]

    def test_datetime_subelement_verbose_writes_default(self) -> None:
        """No business rule could be found for this behaviour."""
        obj = Mock(ns="", name_spaces={}, begin=None)
        element = config.etree.Element("parent")

        datetime_subelement(
            obj,
            element=element,
            attr_name="begin",
            node_name="begin",
            precision=None,
            verbosity=Verbosity.verbose,
            default="2000",
        )

        assert element.findtext("begin") == "2000"

    def test_datetime_subelement_kwarg_strict_error_names_expected_type(self) -> None:
        """No business rule could be found for this behaviour."""
        element = config.etree.fromstring("<TimeStamp><when>2000-13</when></TimeStamp>")

        with pytest.raises(KMLParseError, match=r"expected: DateTime\. "):
            datetime_subelement_kwarg(
                element=element,
                ns="",
                name_spaces={},
                node_name="when",
                kwarg="timestamp",
                classes=(KmlDateTime,),
                strict=True,
            )

    def test_datetime_subelement_list_terse_omits_default(self) -> None:
        """No business rule could be found for this behaviour."""
        whens = (KmlDateTime(date(2023, 1, 1)),)
        obj = Mock(ns="", name_spaces={}, whens=whens)
        element = config.etree.Element("Track")

        datetime_subelement_list(
            obj,
            element=element,
            attr_name="whens",
            node_name="when",
            precision=None,
            verbosity=Verbosity.terse,
            # pyrefly: ignore[bad-argument-type]
            default=whens,  # ty: ignore[invalid-argument-type]
        )

        assert len(element) == 0

    def test_datetime_subelement_list_kwarg_error_names_expected_type(self) -> None:
        """No business rule could be found for this behaviour."""
        element = config.etree.fromstring("<Track><when>2020-13-01</when></Track>")

        with pytest.raises(KMLParseError, match=r"expected: DateTime\. "):
            datetime_subelement_list_kwarg(
                element=element,
                ns="",
                name_spaces={},
                node_name="when",
                kwarg="whens",
                classes=(KmlDateTime,),
                strict=True,
            )

    def test_get_value_missing_attribute_is_none(self) -> None:
        """No business rule could be found for this behaviour."""
        res = get_value(
            # pyrefly: ignore[bad-argument-type]
            Node(),  # ty: ignore[invalid-argument-type]
            attr_name="missing",
            verbosity=Verbosity.normal,
            default=None,
        )

        assert res is None

    def test_subelement_bool_kwarg_error_names_expected_type(self) -> None:
        """No business rule could be found for this behaviour."""
        element = config.etree.fromstring("<parent><node>abc</node></parent>")

        with pytest.raises(KMLParseError, match=r"expected: Boolean\. "):
            subelement_bool_kwarg(
                element=element,
                ns="",
                name_spaces={},
                node_name="node",
                kwarg="a",
                classes=(bool,),
                strict=True,
            )

    def test_subelement_enum_kwarg_error_names_expected_type(self) -> None:
        """No business rule could be found for this behaviour."""
        element = config.etree.fromstring("<parent><node>abc</node></parent>")

        with pytest.raises(KMLParseError, match=r"expected: Enum\. "):
            subelement_enum_kwarg(
                element=element,
                ns="",
                name_spaces={},
                node_name="node",
                kwarg="a",
                classes=(Color,),
                strict=True,
            )

    def test_subelement_float_kwarg_reports_expected_float(self) -> None:
        """No business rule could be found for this behaviour."""
        element = config.etree.fromstring("<parent><node>abc</node></parent>")

        with pytest.raises(KMLParseError, match=r"expected: Float\. "):
            subelement_float_kwarg(
                element=element,
                ns="",
                name_spaces={},
                node_name="node",
                kwarg="a",
                classes=(float,),
                strict=True,
            )

    def test_subelement_int_kwarg_error_names_expected_type(self) -> None:
        """No business rule could be found for this behaviour."""
        element = config.etree.fromstring("<parent><node>abc</node></parent>")

        with pytest.raises(KMLParseError, match=r"expected: Integer\. "):
            subelement_int_kwarg(
                element=element,
                ns="",
                name_spaces={},
                node_name="node",
                kwarg="a",
                classes=(int,),
                strict=True,
            )

    def test_xml_subelement_list_missing_attribute_adds_nothing(self) -> None:
        """No business rule could be found for this behaviour."""
        element = config.etree.Element("parent")

        xml_subelement_list(
            # pyrefly: ignore[bad-argument-type]
            obj=object(),  # ty: ignore[invalid-argument-type]
            element=element,
            attr_name="features",
            node_name="",
            precision=None,
            verbosity=Verbosity.normal,
            default=None,
        )

        assert len(element) == 0

    def test_xml_subelement_list_kwarg_ordered_passes_name_spaces(self) -> None:
        """
        Keep the contents of updated objects in KML 2.1.

        Users reading KML with a non-default namespace (KML 2.1) must get the
        contents of the objects in an Update, not silently empty ones.
        """
        create = Create.from_string(
            '<Create xmlns="http://earth.google.com/kml/2.1">'
            "<Folder><name>new folder</name></Folder></Create>",
            name_spaces={"kml": "{http://earth.google.com/kml/2.1}"},
        )

        assert create.objects[0].name == "new folder"

    def test_xml_subelement_list_kwarg_ordered_without_matches(self) -> None:
        """No business rule could be found for this behaviour."""
        element = config.etree.Element("parent")

        res = xml_subelement_list_kwarg_ordered(
            element=element,
            ns_ids=("kml",),
            name_spaces={"kml": ""},
            node_name="Folder",
            kwarg="objects",
            classes=(Document,),
            strict=True,
        )

        assert res == {}

    def test_xml_subelement_list_multi_ns_kwarg_collects_each_namespace(
        self,
    ) -> None:
        """Subelements are collected namespace by namespace, not in file order."""
        element = config.etree.Element("parent")
        for ns, id_ in (("{b}", "second"), ("{a}", "first")):
            config.etree.SubElement(element, f"{ns}TimeStamp").set("id", id_)

        result = xml_subelement_list_multi_ns_kwarg(
            element=element,
            ns_ids=("a", "b"),
            name_spaces={"a": "{a}", "b": "{b}"},
            node_name="TimeStamp",
            kwarg="times",
            classes=(TimeStamp,),
            strict=True,
        )

        assert [times.id for times in result["times"]] == ["first", "second"]  # type: ignore[attr-defined]

    def test_xml_subelement_list_multi_ns_kwarg_no_subelements(self) -> None:
        """No business rule could be found for this behaviour."""
        element = config.etree.Element("parent")

        result = xml_subelement_list_multi_ns_kwarg(
            element=element,
            ns_ids=("kml",),
            name_spaces={"kml": ""},
            node_name="TimeStamp",
            kwarg="times",
            classes=(TimeStamp,),
            strict=True,
        )

        assert result == {}

    def test_text_subelement_list_verbose_writes_default(self) -> None:
        """A registered default must appear in verbose output when nothing is set."""
        obj = Mock(ns="", values=None)
        element = config.etree.Element("parent")

        text_subelement_list(
            obj,
            element=element,
            attr_name="values",
            node_name="value",
            precision=None,
            verbosity=Verbosity.verbose,
            default=["A"],  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]
        )

        assert [child.text for child in element] == ["A"]
