# Copyright (C) 2023  Christian Ledermann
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
"""Test the gx classes."""

import pytest

import fastkml as kml
from fastkml import data
from fastkml.enums import DataType
from fastkml.exceptions import KMLSchemaError
from fastkml.helpers import int_subelement
from fastkml.helpers import subelement_int_kwarg
from fastkml.registry import RegistryItem
from fastkml.registry import registry
from tests.base import Leptris
from tests.base import Lxml
from tests.base import Pyuppsala
from tests.base import StdLibrary


class TestStdLibrary(StdLibrary):
    """Test with the standard library."""

    def test_schema_requires_id(self) -> None:
        with pytest.raises(KMLSchemaError):
            kml.Schema("")

    def test_simple_field_from_string_0(self) -> None:
        doc = (
            '<SimpleField name="0" type="string">'
            "<displayName>0</displayName></SimpleField>"
        )

        sf = data.SimpleField.from_string(doc)

        assert sf.name == "0"
        assert sf.type_ == DataType("string")
        assert sf.display_name == "0"

    def test_schema(self) -> None:
        ns = "{http://www.opengis.net/kml/2.2}"
        s = kml.Schema(ns=ns, id="some_id")
        assert not list(s.fields)
        field = data.SimpleField(
            name="Integer",
            type_=DataType.int_,
            display_name="An Integer",
        )
        s.append(field)
        assert s.fields[0] == field
        s.fields = []
        assert not s.fields
        fields = {
            "type_": DataType.int_,
            "name": "Integer",
            "display_name": "An Integer",
        }
        s.fields = [data.SimpleField(**fields)]  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]
        assert s.fields[0] == data.SimpleField(**fields)  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]

    def test_schema_from_string(self) -> None:
        doc = """<Schema name="TrailHeadType" id="TrailHeadTypeId"
                  xmlns="http://www.opengis.net/kml/2.2">
            <SimpleField type="string" name="TrailHeadName">
              <displayName><![CDATA[<b>Trail Head Name</b>]]></displayName>
            </SimpleField>
            <SimpleField type="double" name="TrailLength">
              <displayName><![CDATA[<i>The length in miles</i>]]></displayName>
            </SimpleField>
            <SimpleField type="int" name="ElevationGain">
              <displayName><![CDATA[<i>change in altitude</i>]]></displayName>
            </SimpleField>
          </Schema> """

        s = kml.Schema.from_string(doc, ns=None)

        assert len(s.fields) == 3
        assert s.fields[0].type_ == DataType("string")
        assert s.fields[1].type_ == DataType("double")
        assert s.fields[2].type_ == DataType("int")
        assert s.fields[0].name == "TrailHeadName"
        assert s.fields[1].name == "TrailLength"
        assert s.fields[2].name == "ElevationGain"
        assert s.fields[0].display_name == "<b>Trail Head Name</b>"
        assert s.fields[1].display_name == "<i>The length in miles</i>"
        assert s.fields[2].display_name == "<i>change in altitude</i>"
        s1 = kml.Schema.from_string(s.to_string(), ns=None)
        assert len(s1.fields) == 3
        assert s1.fields[0].type_ == DataType("string")
        assert s1.fields[1].name == "TrailLength"
        assert s1.fields[2].display_name == "<i>change in altitude</i>"
        assert s.to_string() == s1.to_string()
        doc1 = (
            '<kml xmlns="http://www.opengis.net/kml/2.2">'
            f"<Document>{doc}</Document></kml>"
        )
        k = kml.KML.from_string(doc1, ns=None)
        d = k.features[0]
        assert isinstance(d, kml.Document)
        s2 = d.schemata[0]
        assert s.to_string() == s2.to_string()
        k1 = kml.KML.from_string(k.to_string())
        assert "Schema" in k1.to_string()
        assert "SimpleField" in k1.to_string()
        assert k1.to_string().replace("kml:", "").replace(
            ":kml",
            "",
        ) == k.to_string().replace("kml:", "").replace(":kml", "")

    def test_schema_data(self) -> None:
        ns = "{http://www.opengis.net/kml/2.2}"
        assert not data.SchemaData()
        assert not data.SchemaData(ns=ns)
        sd = data.SchemaData(ns=ns, schema_url="#default")
        assert not sd
        sd.append_data(data.SimpleData(value="text", name="Some Text"))
        assert len(sd.data) == 1
        assert sd
        sd.append_data(data.SimpleData(value="1", name="Integer"))
        assert len(sd.data) == 2
        assert sd.data[0].value == "text"
        assert sd.data[0].name == "Some Text"
        assert sd.data[1].value == "1"
        new_data = [
            data.SimpleData(value="text", name="Some new Text"),
            data.SimpleData(value="2", name="Integer"),
        ]
        sd.data = new_data
        assert len(sd.data) == 2
        assert sd.data[0].value == "text"
        assert sd.data[0].name == "Some new Text"
        assert sd.data[1].name == "Integer"
        assert sd.data[1].value == "2"

    def test_untyped_extended_data(self) -> None:
        ns = "{http://www.opengis.net/kml/2.2}"
        k = kml.KML(ns=ns)

        p = kml.Placemark(ns, id="id", name="name", description="description")
        p.extended_data = kml.ExtendedData(
            ns=ns,
            elements=[
                data.Data(ns=ns, name="info", value="so much to see"),
                data.Data(
                    ns=ns,
                    name="weather",
                    display_name="Weather",
                    value="blue skies",
                ),
            ],
        )

        assert len(p.extended_data.elements) == 2
        k.append(p)

        k2 = kml.KML.from_string(k.to_string())

        placemark = k2.features[0]
        assert isinstance(placemark, kml.Placemark)
        extended_data = placemark.extended_data
        assert extended_data is not None
        assert len(extended_data.elements) == 2
        info, weather = extended_data.elements
        assert isinstance(info, data.Data)
        assert isinstance(weather, data.Data)
        assert info.name == "info"
        assert info.value == "so much to see"
        assert info.display_name is None
        assert weather.name == "weather"
        assert weather.value == "blue skies"
        assert weather.display_name == "Weather"

    def test_untyped_extended_data_nested(self) -> None:
        ns = "{http://www.opengis.net/kml/2.2}"
        k = kml.KML(ns=ns)

        d = kml.Document(ns, id="docid", name="doc name", description="doc description")
        d.extended_data = kml.ExtendedData(
            ns=ns,
            elements=[data.Data(ns=ns, name="type", value="Document")],
        )

        f = kml.Folder(ns, id="fid", name="f name", description="f description")
        f.extended_data = kml.ExtendedData(
            ns=ns,
            elements=[data.Data(ns=ns, name="type", value="Folder")],
        )

        k.append(d)
        d.append(f)

        k2 = kml.KML.from_string(k.to_string())

        document = k2.features[0]
        assert isinstance(document, kml.Document)
        folder = document.features[0]
        assert isinstance(folder, kml.Folder)
        document_data = document.extended_data
        folder_data = folder.extended_data

        assert document_data is not None
        doc_element = document_data.elements[0]
        assert isinstance(doc_element, data.Data)
        assert doc_element.name == "type"
        assert doc_element.value == "Document"

        assert folder_data is not None
        folder_element = folder_data.elements[0]
        assert isinstance(folder_element, data.Data)
        assert folder_element.name == "type"
        assert folder_element.value == "Folder"

    def test_extended_data(self) -> None:
        doc = """<kml xmlns="http://www.opengis.net/kml/2.2">
          <Placemark>
            <name>Simple placemark</name>
            <description></description>
            <Point>
              <coordinates>-122.0822035425683,37.42228990140251,0</coordinates>
            </Point>
            <ExtendedData>
              <Data name="holeNumber">
                <displayName><![CDATA[
                    <b>This is hole </b>
                ]]></displayName>
                <value>1</value>
              </Data>
              <Data name="holePar">
                <displayName><![CDATA[
                  <i>The par for this hole is </i>
                ]]></displayName>
                <value>4</value>
              </Data>
              <SchemaData schemaUrl="#TrailHeadTypeId">
                <SimpleData name="TrailHeadName">Mount Everest</SimpleData>
                <SimpleData name="TrailLength">347.45</SimpleData>
                <SimpleData name="ElevationGain">10000</SimpleData>
              </SchemaData>
            </ExtendedData>
          </Placemark>
        </kml>"""

        k = kml.KML.from_string(doc)

        placemark = k.features[0]
        assert isinstance(placemark, kml.Placemark)
        extended_data = placemark.extended_data

        assert extended_data is not None
        hole_number, hole_par, sd = extended_data.elements
        assert isinstance(hole_number, data.Data)
        assert hole_number.name == "holeNumber"
        assert hole_number.value == "1"
        assert isinstance(hole_number.display_name, str)
        assert "<b>This is hole </b>" in hole_number.display_name

        assert isinstance(hole_par, data.Data)
        assert hole_par.name == "holePar"
        assert hole_par.value == "4"
        assert isinstance(hole_par.display_name, str)
        assert "<i>The par for this hole is </i>" in hole_par.display_name
        assert isinstance(sd, data.SchemaData)
        assert sd.data[0].name == "TrailHeadName"
        assert sd.data[0].value == "Mount Everest"
        assert sd.data[1].name == "TrailLength"
        assert sd.data[1].value == "347.45"
        assert sd.data[2].name == "ElevationGain"
        assert sd.data[2].value == "10000"

    def test_schema_data_from_str(self) -> None:
        doc = """<SchemaData schemaUrl="#TrailHeadTypeId"
                 xmlns="http://www.opengis.net/kml/2.2">
          <SimpleData name="TrailHeadName">Pi in the sky</SimpleData>
          <SimpleData name="TrailLength">3.14159</SimpleData>
          <SimpleData name="ElevationGain">10</SimpleData>
        </SchemaData>"""

        sd = data.SchemaData.from_string(doc)
        assert sd.schema_url == "#TrailHeadTypeId"
        assert sd.data[0].name == "TrailHeadName"
        assert sd.data[0].value == "Pi in the sky"
        assert sd.data[1].name == "TrailLength"
        assert sd.data[1].value == "3.14159"
        assert sd.data[2].name == "ElevationGain"
        assert sd.data[2].value == "10"
        sd1 = data.SchemaData.from_string(sd.to_string())
        assert sd1.schema_url == "#TrailHeadTypeId"
        assert sd.to_string() == sd1.to_string()

    def test_data_from_string(self) -> None:
        doc = """<Data name="holeNumber" xmlns="http://www.opengis.net/kml/2.2">
          <displayName><![CDATA[
              <b>This is hole </b>
          ]]></displayName>
          <value>1</value>
        </Data>"""

        d = data.Data.from_string(doc)
        assert d.name == "holeNumber"
        assert d.value == "1"
        assert isinstance(d.display_name, str)
        assert "<b>This is hole </b>" in d.display_name
        d1 = data.Data.from_string(d.to_string())
        assert d1.name == "holeNumber"
        assert d.to_string() == d1.to_string()

    def test_incomplete_data_is_left_out_of_extended_data(self) -> None:
        """
        A Data lacking a name or a value is left out of ExtendedData.

        Otherwise users get nameless or valueless <Data> entries (fastkml/data.py).
        """
        complete = data.Data(name="holeNumber", value="1")

        extended_data = kml.ExtendedData(
            elements=[
                data.Data(name="info"),
                data.Data(value="so much to see"),
                complete,
            ],
        )

        assert extended_data.elements == [complete]

    def test_data_keeps_explicit_empty_namespace(self) -> None:
        """
        An explicitly given namespace, even the empty one, is used for Data.

        Otherwise it is silently replaced by the default KML namespace.
        """
        d = data.Data(ns="", name="holeNumber", value="1")

        assert d.ns == ""

    def test_data_uses_custom_name_spaces(self) -> None:
        """
        Caller-supplied namespace prefixes apply to a Data element.

        Otherwise documents using another KML namespace are mishandled.
        """
        kml_ns = "{http://earth.google.com/kml/2.2}"

        d = data.Data(name_spaces={"kml": kml_ns}, name="holeNumber", value="1")

        assert d.name_spaces["kml"] == kml_ns
        assert d.ns == kml_ns

    def test_data_from_string_keeps_id_and_target_id(self) -> None:
        """
        A Data read from KML keeps its id and targetId.

        Otherwise users cannot reference or update it, e.g. via Update
        (fastkml/kml_base.py, _BaseObject docstring).
        """
        doc = (
            '<Data xmlns="http://www.opengis.net/kml/2.2" '
            'id="data-id" targetId="target-id" name="holeNumber">'
            "<value>1</value></Data>"
        )

        d = data.Data.from_string(doc)

        assert d.id == "data-id"
        assert d.target_id == "target-id"

    def test_extended_data_keeps_explicit_namespace(self) -> None:
        """
        ExtendedData built in a chosen namespace stays in that namespace.

        Otherwise it is silently written in the default KML namespace.
        """
        extended_data = kml.ExtendedData(ns="")

        assert extended_data.ns == ""

    def test_extended_data_keeps_custom_name_spaces(self) -> None:
        """
        Caller-supplied prefixes override the defaults on ExtendedData.

        Otherwise it is resolved against the wrong XML namespace.
        """
        name_spaces = {"kml": "{http://example.com/kml}"}

        extended_data = kml.ExtendedData(name_spaces=name_spaces)

        assert extended_data.name_spaces["kml"] == "{http://example.com/kml}"

    def test_extended_data_keeps_additional_keyword_arguments(self) -> None:
        """
        Extra keyword arguments are kept as attributes of ExtendedData.

        Otherwise information passed by the caller is silently discarded.
        """
        extended_data = kml.ExtendedData(custom="value")

        assert extended_data.custom == "value"  # type: ignore[attr-defined]

    def test_schema_keeps_explicit_namespace(self) -> None:
        """
        A Schema keeps an explicitly given XML namespace.

        Otherwise KML users get it written under the default namespace.
        """
        s = kml.Schema(ns="", id="some_id")

        assert s.ns == ""

    def test_schema_keeps_custom_name_spaces(self) -> None:
        """
        A Schema keeps user-supplied namespace prefixes.

        Otherwise custom namespace mappings are silently lost.
        """
        s = kml.Schema(name_spaces={"ex": "http://example.com/ns"}, id="some_id")

        assert s.name_spaces["ex"] == "http://example.com/ns"

    def test_schema_keeps_additional_keyword_arguments(self) -> None:
        """
        A Schema retains additional attributes given to it.

        Otherwise they are silently discarded.
        """
        s = kml.Schema(id="some_id", custom="value")

        assert s.custom == "value"  # type: ignore[attr-defined]

    def test_schema_repr_eval_round_trip(self) -> None:
        """
        Evaluating the repr of a Schema rebuilds an equal Schema.

        Otherwise the repr of a Schema, or a Document holding one, is unusable.
        """
        ns = "{http://www.opengis.net/kml/2.2}"
        schema = kml.Schema(ns=ns, id="some_id", name="some_name")

        new_schema = eval(repr(schema), {}, {"fastkml": kml})  # noqa: S307

        assert new_schema == schema

    def test_schema_data_keeps_base_object_arguments(self) -> None:
        """
        SchemaData keeps its namespace, id, targetId and extra attributes.

        Otherwise KML users lose them and references to the element break.
        """
        sd = data.SchemaData(
            ns="{http://example.com/ns}",
            name_spaces={"ex": "http://example.com/ns"},
            id="sd-1",
            target_id="target-1",
            custom="value",
        )

        assert sd.ns == "{http://example.com/ns}"
        assert sd.name_spaces["ex"] == "http://example.com/ns"
        assert sd.id == "sd-1"
        assert sd.target_id == "target-1"
        assert sd.custom == "value"  # type: ignore[attr-defined]

    def test_schema_data_repr_can_be_evaluated(self) -> None:
        """
        Evaluating the repr of a SchemaData rebuilds the same custom data.

        A malformed repr breaks that round trip (tests/hypothesis/common.py).
        """
        schema_data = data.SchemaData(
            schema_url="#TrailHeadTypeId",
            data=[data.SimpleData(name="TrailHeadName", value="Pi in the sky")],
        )

        new_schema_data = eval(  # noqa: S307
            repr(schema_data),
            {},
            {"fastkml": kml},
        )

        assert new_schema_data == schema_data

    def test_simple_data_requires_name_and_value(self) -> None:
        """
        A SimpleData lacking a field name or a value carries no usable data.

        It must be left out of a Feature's KML (docs/contributing.md).
        """
        assert not data.SimpleData(name="Integer")
        assert not data.SimpleData(value="1")

    def test_simple_data_keeps_explicit_namespace(self) -> None:
        """
        A SimpleData in a non-default KML namespace stays in that namespace.

        Otherwise users of that namespace do not find the custom field value.
        """
        ns = "{http://earth.google.com/kml/2.1}"

        simple_data = data.SimpleData(ns=ns, name="TrailLength", value="347.45")

        assert simple_data.ns == ns

    def test_simple_data_uses_custom_name_spaces(self) -> None:
        """
        Caller-supplied namespace prefixes apply to a SimpleData element.

        Otherwise it is serialized in the default KML namespace.
        """
        ns = "{http://earth.google.com/kml/2.1}"

        simple_data = data.SimpleData(
            name_spaces={"kml": ns},
            name="TrailLength",
            value="347.45",
        )

        assert simple_data.name_spaces["kml"] == ns
        assert simple_data.ns == ns

    def test_simple_data_keeps_additional_keyword_arguments(self) -> None:
        """
        Extra keyword arguments, as used by extensions, are kept on SimpleData.

        Otherwise an extension's own attributes are silently discarded.
        """
        simple_data = data.SimpleData(
            name="TrailLength",
            value="347.45",
            unit="km",
        )

        assert simple_data.unit == "km"  # type: ignore[attr-defined]

    def test_simple_data_repr_round_trip(self) -> None:
        """
        Evaluating the repr of a SimpleData rebuilds an equal object.

        Otherwise users cannot reconstruct a document's custom fields from it.
        """
        simple_data = data.SimpleData(name="Integer", value="1")

        restored = eval(repr(simple_data), {}, {"fastkml": kml})  # noqa: S307

        assert restored == simple_data

    def test_schema_omits_incomplete_simple_fields(self) -> None:
        """
        A schema field must declare both name and type, otherwise it is ignored.

        Incomplete fields must not be published (SimpleField docstring,
        fastkml/data.py).
        """
        schema = kml.Schema(
            id="some_id",
            fields=[
                data.SimpleField(name="name_only"),
                data.SimpleField(type_=DataType.string),
                data.SimpleField(name="complete", type_=DataType.int_),
            ],
        )

        written = kml.Schema.from_string(schema.to_string())

        assert [field.name for field in written.fields] == ["complete"]

    def test_simple_field_keeps_namespaces_and_extra_arguments(self) -> None:
        """
        A SimpleField keeps its namespace, prefix mapping and extra attributes.

        Otherwise users of custom or un-namespaced KML get schema fields written
        differently or lose information.
        """
        sf = data.SimpleField(
            ns="{http://example.com/kml}",
            name_spaces={"ex": "{http://example.com/ex}"},
            custom="value",
        )

        assert sf.ns == "{http://example.com/kml}"
        assert sf.name_spaces["ex"] == "{http://example.com/ex}"
        assert sf.custom == "value"  # type: ignore[attr-defined]

    def test_simple_field_repr_round_trip(self) -> None:
        """
        Evaluating the repr of a SimpleField rebuilds an equal declaration.

        A malformed repr breaks that round trip (tests/repr_eq_test.py).
        """
        field = data.SimpleField(
            name="Elevation",
            type_=DataType.int_,
            display_name="Elevation in m",
        )

        restored = eval(  # noqa: S307
            repr(field),
            {"fastkml": kml, "DataType": DataType},
        )

        assert restored == field

    def test_data_keeps_additional_keyword_arguments(self) -> None:
        """No business rule could be found for this behaviour."""
        d = data.Data(name="holeNumber", value="1", custom="extra")

        assert d.custom == "extra"  # type: ignore[attr-defined]

    def test_schema_requires_id_error_message(self) -> None:
        """No business rule could be found for this behaviour."""
        with pytest.raises(KMLSchemaError, match=r"^Id is required for schema$"):
            kml.Schema("")


class TestLxml(Lxml, TestStdLibrary):
    """Test with lxml."""


class TestPyuppsala(Pyuppsala, TestStdLibrary):
    """Test with pyuppsala."""


class TestCustomExtendedData(StdLibrary):
    def test_only_registered_custom_values_is_not_empty(self) -> None:
        class CustomExtendedData(data.ExtendedData):
            """Subclass to keep the registration out of ExtendedData."""

        registry.register(
            CustomExtendedData,
            RegistryItem(
                ns_ids=("kml",),
                attr_name="number",
                node_name="number",
                classes=(int,),
                get_kwarg=subelement_int_kwarg,
                set_element=int_subelement,
            ),
        )

        assert not CustomExtendedData()
        assert CustomExtendedData(number=14)
        assert CustomExtendedData(number=0)
        assert "number>14</" in CustomExtendedData(number=14).to_string()


class TestCustomExtendedDataLxml(Lxml, TestCustomExtendedData):
    """Test with lxml."""


class TestCustomExtendedDataPyuppsala(Pyuppsala, TestCustomExtendedData):
    """Test with pyuppsala."""


class TestLeptris(Leptris, TestStdLibrary):
    """Test with leptris."""


class TestCustomExtendedDataLeptris(Leptris, TestCustomExtendedData):
    """Test with leptris."""
