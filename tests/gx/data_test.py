# Copyright (C) 2025  Christian Ledermann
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
"""Test the gx.data classes."""

from typing import cast

import fastkml as kml
from fastkml.data import Schema
from fastkml.data import SchemaData
from fastkml.enums import DataType
from fastkml.gx.data import SimpleArrayData
from fastkml.gx.data import SimpleArrayField
from tests.base import Leptris
from tests.base import Lxml
from tests.base import Pyuppsala
from tests.base import StdLibrary


class TestStdLibrary(StdLibrary):
    """Test with the standard library."""

    def test_simple_array_field_from_string_0(self) -> None:
        doc = (
            '<SimpleArrayField name="0" type="string">'
            "<displayName>0</displayName></SimpleArrayField>"
        )

        sf = SimpleArrayField.from_string(doc)

        assert sf.name == "0"
        assert sf.type_ == DataType("string")
        assert sf.display_name == "0"

    def test_schema(self) -> None:
        ns = "{http://www.opengis.net/kml/2.2}"
        s = Schema(ns=ns, id="some_id")
        assert not list(s.array_fields)
        field = SimpleArrayField(
            name="Integer",
            type_=DataType.int_,
            display_name="An Integer",
        )
        s.append(field)
        assert not s.fields
        assert s.array_fields[0] == field
        s.array_fields = []
        assert not s.array_fields
        fields = {
            "type_": DataType.int_,
            "name": "Integer",
            "display_name": "An Integer",
        }
        s.array_fields = [SimpleArrayField(**fields)]  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]
        assert s.array_fields[0] == SimpleArrayField(**fields)  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]

    def test_schema_from_string(self) -> None:
        doc = """    <Schema id="schema"
        xmlns="http://www.opengis.net/kml/2.2"
        xmlns:gx="http://www.google.com/kml/ext/2.2">
      <SimpleField type="string" name="TrailHeadName">
        <displayName><![CDATA[<b>Trail Head Name</b>]]></displayName>
      </SimpleField>
      <gx:SimpleArrayField name="heartrate" type="int">
        <displayName>Heart Rate</displayName>
      </gx:SimpleArrayField>
      <gx:SimpleArrayField name="cadence" type="int">
        <displayName>Cadence</displayName>
      </gx:SimpleArrayField>
      <gx:SimpleArrayField name="power" type="float">
        <displayName>Power</displayName>
      </gx:SimpleArrayField>
    </Schema>"""

        s = Schema.from_string(doc, ns=None)

        assert len(s.fields) == 1
        assert s.fields[0].type_ == DataType("string")
        assert s.fields[0].name == "TrailHeadName"
        assert s.fields[0].display_name == "<b>Trail Head Name</b>"

        assert len(s.array_fields) == 3
        assert s.array_fields[0].type_ == DataType("int")
        assert s.array_fields[1].type_ == DataType("int")
        assert s.array_fields[2].type_ == DataType("float")
        assert s.array_fields[0].name == "heartrate"
        assert s.array_fields[1].name == "cadence"
        assert s.array_fields[2].name == "power"
        assert s.array_fields[0].display_name == "Heart Rate"
        assert s.array_fields[1].display_name == "Cadence"
        assert s.array_fields[2].display_name == "Power"

        s1 = Schema.from_string(s.to_string(), ns=None)
        assert len(s1.fields) == 1
        assert s1.fields[0].type_ == DataType("string")
        assert s1.fields[0].name == "TrailHeadName"
        assert s1.fields[0].display_name == "<b>Trail Head Name</b>"

        assert len(s1.array_fields) == 3
        assert s1.array_fields[0].type_ == DataType("int")
        assert s1.array_fields[1].name == "cadence"
        assert s1.array_fields[2].display_name == "Power"
        assert s.to_string() == s1.to_string()
        doc1 = (
            '<kml xmlns="http://www.opengis.net/kml/2.2">'
            f"<Document>{doc}</Document></kml>"
        )
        k = kml.KML.from_string(doc1, ns=None)
        d = cast("kml.Document", k.features[0])
        s2 = d.schemata[0]
        assert s.to_string() == s2.to_string()
        k1 = kml.KML.from_string(k.to_string())
        assert "Schema" in k1.to_string()
        assert "SimpleArrayField" in k1.to_string()
        assert k1.to_string().replace("kml:", "").replace(
            ":kml",
            "",
        ) == k.to_string().replace("kml:", "").replace(":kml", "")

    def test_schema_data(self) -> None:
        ns = "{http://www.opengis.net/kml/2.2}"
        sd = SchemaData(ns=ns, schema_url="#default")
        assert not sd
        sd.append_data(SimpleArrayData(data=["some", "text"], name="Some Text"))
        assert not sd.data
        assert len(sd.array_data) == 1
        assert sd
        sd.append_data(SimpleArrayData(data=["1", "10"], name="Integer"))
        assert len(sd.array_data) == 2
        assert sd.array_data[0].name == "Some Text"
        assert sd.array_data[0].data == ["some", "text"]
        assert sd.array_data[1].data == ["1", "10"]
        new_data = [
            SimpleArrayData(data=["new", "text"], name="Some new Text"),
            SimpleArrayData(data=["2", "20"], name="Integer"),
        ]
        sd.array_data = new_data
        assert len(sd.array_data) == 2
        assert sd.array_data[0].name == "Some new Text"
        assert sd.array_data[0].data == ["new", "text"]
        assert sd.array_data[1].name == "Integer"
        assert sd.array_data[1].data == ["2", "20"]

    def test_schema_data_from_str(self) -> None:
        doc = """<SchemaData schemaUrl="#schema"
                  xmlns:gx="http://www.google.com/kml/ext/2.2"
                  xmlns="http://www.opengis.net/kml/2.2">
            <SimpleData name="TrailHeadName">Mount Everest</SimpleData>
            <gx:SimpleArrayData name="cadence">
            <gx:value>86</gx:value>
            <gx:value>103</gx:value>
            </gx:SimpleArrayData>
            <gx:SimpleArrayData name="heartrate">
            <gx:value>181</gx:value>
            <gx:value>177</gx:value>
            </gx:SimpleArrayData>
            <gx:SimpleArrayData name="power">
            <gx:value>327.0</gx:value>
            <gx:value>177.0</gx:value>
            </gx:SimpleArrayData>
            </SchemaData>"""

        sd = SchemaData.from_string(doc)
        assert sd.schema_url == "#schema"
        assert sd.data[0].name == "TrailHeadName"
        assert sd.data[0].value == "Mount Everest"
        assert sd.array_data[0].name == "cadence"
        assert sd.array_data[0].data == ["86", "103"]
        assert sd.array_data[1].name == "heartrate"
        assert sd.array_data[1].data == ["181", "177"]
        assert sd.array_data[2].name == "power"
        assert sd.array_data[2].data == ["327.0", "177.0"]
        sd1 = SchemaData.from_string(sd.to_string())
        assert sd1.schema_url == "#schema"
        assert sd.to_string() == sd1.to_string()
        assert sd1.array_data == sd.array_data

    def test_simple_array_data_without_name_or_values_is_falsy(self) -> None:
        """
        Consumers must never receive unnamed or empty gx array columns.

        A SimpleArrayData lacking a name or values is left out of the written KML
        (docs/extended_data.md).
        """
        assert not SimpleArrayData(name="cadence")
        assert not SimpleArrayData(data=["86"])

    def test_simple_array_data_keeps_explicit_namespace(self) -> None:
        """An array built in a given namespace stays in it, or KML gets mixed."""
        array_data = SimpleArrayData(ns="{http://example.com/gx}")

        assert array_data.ns == "{http://example.com/gx}"

    def test_simple_array_data_uses_custom_name_spaces(self) -> None:
        """A user's namespace mapping is applied, not silently the default one."""
        array_data = SimpleArrayData(name_spaces={"gx": "{http://example.com/gx}"})

        assert array_data.ns == "{http://example.com/gx}"

    def test_simple_array_data_keeps_id_and_target_id(self) -> None:
        """Losing id or targetId breaks the author's references and Updates."""
        array_data = SimpleArrayData(id="cadence-1", target_id="cadence-0")

        assert array_data.id == "cadence-1"
        assert array_data.target_id == "cadence-0"

    def test_simple_array_data_repr_round_trip(self) -> None:
        """
        A developer can evaluate the repr to reproduce track data when debugging.

        See tests/repr_eq_test.py.
        """
        array_data = SimpleArrayData(data=["86", "103"], name="cadence")

        assert eval(repr(array_data), {}, {"fastkml": kml}) == array_data  # noqa: S307

    def test_schema_ignores_incomplete_simple_array_field(self) -> None:
        """
        Users' KML never contains a half-declared custom field.

        A gx:SimpleArrayField missing its name or type is ignored
        (SimpleArrayField docstring in fastkml/gx/data.py).
        """
        schema = Schema(
            id="some_id",
            array_fields=[
                SimpleArrayField(name="heartrate"),
                SimpleArrayField(type_=DataType.int_),
            ],
        )

        assert "SimpleArrayField" not in schema.to_string()

    def test_simple_array_field_keeps_explicit_namespace(self) -> None:
        """A field is not rewritten under a namespace the document does not use."""
        field = SimpleArrayField(ns="", name="cadence", type_=DataType.int_)

        assert field.ns == ""

    def test_simple_array_field_keeps_custom_name_spaces(self) -> None:
        """Namespace prefixes a user declares must not be silently lost."""
        name_spaces = {"foo": "{http://example.com/foo}"}

        field = SimpleArrayField(name_spaces=name_spaces)

        assert field.name_spaces["foo"] == "{http://example.com/foo}"

    def test_simple_array_field_keeps_extra_kwargs(self) -> None:
        """Extra keyword arguments are retained, not silently discarded."""
        field = SimpleArrayField(name="cadence", type_=DataType.int_, extra="value")

        assert field._get_splat() == {"extra": "value"}

    def test_simple_array_field_repr(self) -> None:
        """
        A developer can evaluate the repr to rebuild an equal field when debugging.

        See docs/HISTORY.md.
        """
        field = SimpleArrayField(
            name="Integer",
            type_=DataType.int_,
            display_name="An Integer",
        )

        new_field = eval(  # noqa: S307
            repr(field),
            {},
            {"fastkml": kml, "DataType": DataType},
        )

        assert new_field == field

    def test_simple_array_data_keeps_empty_values(self) -> None:
        """
        An empty value is kept as a gap in the user's track samples.

        Otherwise parsing fails, or later cadence or heart rate readings shift.
        """
        doc = (
            '<gx:SimpleArrayData xmlns:gx="http://www.google.com/kml/ext/2.2" '
            'name="cadence"><gx:value>86</gx:value><gx:value/>'
            "<gx:value>103</gx:value></gx:SimpleArrayData>"
        )

        array_data = SimpleArrayData.from_string(doc)

        assert array_data.data == ["86", None, "103"]

    def test_simple_array_data_reads_unqualified_values(self) -> None:
        """Samples written without the gx prefix are read, not silently lost."""
        doc = (
            '<gx:SimpleArrayData xmlns:gx="http://www.google.com/kml/ext/2.2" '
            'name="cadence"><value>86</value></gx:SimpleArrayData>'
        )

        array_data = SimpleArrayData.from_string(doc)

        assert array_data.data == ["86"]

    def test_simple_array_data_writes_values(self) -> None:
        """Users must not silently lose their sensor samples on KML export."""
        array_data = SimpleArrayData(name="cadence", data=["86", "103"])

        parsed = SimpleArrayData.from_string(array_data.to_string())

        assert parsed.data == ["86", "103"]

    def test_simple_array_data_keeps_additional_kwargs(self) -> None:
        """No business rule could be found for this behaviour."""
        array_data = SimpleArrayData(extra="value")

        assert getattr(array_data, "extra", None) == "value"


class TestLxml(Lxml, TestStdLibrary):
    """Test with lxml."""


class TestPyuppsala(Pyuppsala, TestStdLibrary):
    """Test with pyuppsala."""


class TestLeptris(Leptris, TestStdLibrary):
    """Test with leptris."""
