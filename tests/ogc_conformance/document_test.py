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
"""
Round-trip the top-level, full <kml> documents in the OGC conformance suite.

For each fixture: parse with fastkml.kml.KML.parse(), reproduce it with
to_string(), and diff against the original bytes. Where the diff isn't empty,
the count/content is pinned as a regression baseline rather than asserted as
an aspirational `== []` -- see the module docstrings in this package's other
test files for why fastkml doesn't (and can't, via XSD alone) always achieve a
byte-identical round trip.
"""

from typing import Any

import pytest

import fastkml.kml
import fastkml.validator
from fastkml import config
from fastkml.base import _XMLObject
from fastkml.data import ExtendedData
from fastkml.helpers import attribute_text_kwarg
from fastkml.helpers import node_text
from fastkml.helpers import node_text_kwarg
from fastkml.helpers import text_attribute
from fastkml.helpers import xml_subelement
from fastkml.helpers import xml_subelement_kwarg
from fastkml.registry import RegistryItem
from fastkml.registry import registry
from tests.base import Lxml
from tests.ogc_conformance._helpers import KMLFILEDIR
from tests.ogc_conformance._helpers import actions
from tests.ogc_conformance._helpers import xmldiff

RDF = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
DCT = "http://purl.org/dc/terms/"


class _Custom(_XMLObject):
    """An element in a foreign namespace."""

    def __init__(
        self,
        ns: str | None = None,
        name_spaces: dict[str, str] | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(ns=ns, name_spaces=name_spaces, **kwargs)


# The class names are the tag names of the elements.
class subject(_Custom):  # noqa: N801
    """``<dct:subject>``."""

    _default_nsid = "dct"


class valid(_Custom):  # noqa: N801
    """``<dct:valid>``."""

    _default_nsid = "dct"


class Description(_Custom):
    """``<rdf:Description>``."""

    _default_nsid = "rdf"


@pytest.fixture
def _rdf_extended_data(monkeypatch: pytest.MonkeyPatch) -> None:
    """Register the RDF elements of Document-clean.kml, for one test only."""
    monkeypatch.setattr(
        registry,
        "_registry",
        {cls: list(items) for cls, items in registry._registry.items()},
    )
    monkeypatch.setitem(config.NAME_SPACES, "rdf", f"{{{RDF}}}")
    monkeypatch.setitem(config.NAME_SPACES, "dct", f"{{{DCT}}}")
    config.register_namespaces(rdf=RDF, dct=DCT)

    for cls, ns_id, attr_name, node_name, classes, get_kwarg, set_element in (
        (
            subject,
            "",
            "resource",
            f"{{{RDF}}}resource",
            (str,),
            attribute_text_kwarg,
            text_attribute,
        ),
        (valid, "", "text", "valid", (str,), node_text_kwarg, node_text),
        (
            Description,
            "dct",
            "subject",
            "subject",
            (subject,),
            xml_subelement_kwarg,
            xml_subelement,
        ),
        (
            Description,
            "dct",
            "valid",
            "valid",
            (valid,),
            xml_subelement_kwarg,
            xml_subelement,
        ),
        (
            ExtendedData,
            "rdf",
            "rdf_description",
            "Description",
            (Description,),
            xml_subelement_kwarg,
            xml_subelement,
        ),
    ):
        registry.register(
            cls,
            RegistryItem(
                ns_ids=(ns_id,),
                attr_name=attr_name,
                node_name=node_name,
                classes=classes,
                get_kwarg=get_kwarg,
                set_element=set_element,
            ),
        )


class TestLxml(Lxml):
    """Test with lxml."""

    def test_document_clean(self) -> None:
        """
        A rich document using NetworkLinkControl, atom:author, xal:AddressDetails.

        fastkml doesn't model xal:AddressDetails or the kml root's arbitrary `hint`
        attribute, and reorders/reformats some content, so the diff is pinned by
        action count rather than asserted empty.

        The count dropped from 102 to 97 once ``Change`` was broadened to accept
        any KML object: this fixture's ``Update > Change`` contains a ``TimeSpan``,
        which previously wasn't in ``Change``'s registered classes and was silently
        dropped on parse (and thus missing entirely from the round-tripped output).

        It dropped again, from 97 to 96, once ``Update.operations`` started
        parsing ``Delete``/``Create``/``Change`` in document order instead of
        registration order: this fixture's ``Update`` lists ``Delete`` before
        ``Create``, which the old code silently swapped on every round-trip.

        It dropped from 96 to 88 once the features of containers and the styles of
        features kept the order of the file.
        """
        clean_doc = KMLFILEDIR / "Document-clean.kml"
        expected = clean_doc.read_bytes()

        doc = fastkml.kml.KML.parse(clean_doc)
        diff = xmldiff(doc.to_string(), expected)

        assert len(diff) == 88, diff
        assert fastkml.validator.validate(file_to_validate=clean_doc)
        assert fastkml.validator.validate(element=doc.etree_element())

    @pytest.mark.usefixtures("_rdf_extended_data")
    def test_document_clean_with_custom_extended_data(self) -> None:
        """
        Registering the RDF elements in ExtendedData keeps them on round-trip.

        Without the registration they are dropped, which accounts for 6 of the
        96 actions in ``test_document_clean``.
        """
        clean_doc = KMLFILEDIR / "Document-clean.kml"

        doc = fastkml.kml.KML.parse(clean_doc)
        diff = xmldiff(doc.to_string(), clean_doc.read_bytes())

        assert len(diff) == 82, diff
        assert "<dct:valid" in doc.to_string()
        assert fastkml.validator.validate(element=doc.etree_element())

    def test_document_deprecated(self) -> None:
        """Same content as Document-clean.kml, using KML 2.0-era deprecated tags."""
        deprecated_doc = KMLFILEDIR / "Document-deprecated.kml"
        expected = deprecated_doc.read_bytes()

        doc = fastkml.kml.KML.parse(deprecated_doc)
        diff = xmldiff(doc.to_string(), expected)

        assert len(diff) == 8, diff
        assert fastkml.validator.validate(file_to_validate=deprecated_doc)
        assert fastkml.validator.validate(element=doc.etree_element())

    def test_document_places(self) -> None:
        """
        Two simple Placemarks with a bare "0" altitude (no decimal point).

        fastkml's coordinate serializer always emits at least one decimal digit
        ("0" -> "0.0" by default, "0.00" here since this test passes
        `precision=2`), so this can never be a byte-identical round trip
        regardless of the `precision` passed to to_string() -- pinned as the
        (small) expected diff.
        """
        places_doc = KMLFILEDIR / "Document-places.kml"
        expected = places_doc.read_bytes()

        doc = fastkml.kml.KML.parse(places_doc)
        diff = xmldiff(doc.to_string(precision=2), expected)

        assert diff == [
            actions.UpdateTextIn(
                node="/*/*/*[1]/*[2]/*[1]",
                text="-95.44,40.42,0",
                oldtext="-95.44,40.42,0.00",
            ),
            actions.UpdateTextIn(
                node="/*/*/*[2]/*[2]/*[1]",
                text="-95.43,40.42,0",
                oldtext="-95.43,40.42,0.00",
            ),
        ]
        assert fastkml.validator.validate(file_to_validate=places_doc)
        assert fastkml.validator.validate(element=doc.etree_element())

    def test_document_kml_samples(self) -> None:
        """
        The bundled OGC "KML Samples" showcase document.

        Exercises a wide swath of the format (schemas, styles, overlays, models,
        gx tracks); pinned by action count -- almost entirely int/float text
        reformatting ("2" -> "2.0") plus an unmodeled xsi:schemaLocation attribute.
        """
        kml_samples_doc = KMLFILEDIR / "KML_Samples.kml"
        expected = kml_samples_doc.read_bytes()

        doc = fastkml.kml.KML.parse(kml_samples_doc)
        diff = xmldiff(doc.to_string(), expected)

        assert len(diff) == 94, diff
        assert fastkml.validator.validate(file_to_validate=kml_samples_doc)
        assert fastkml.validator.validate(element=doc.etree_element())

    def test_empty_placemark_without_id(self) -> None:
        """A minimal, empty Placemark with no id -- round-trips byte-identical."""
        empty_placemark = KMLFILEDIR / "emptyPlacemarkWithoutId.xml"
        expected = empty_placemark.read_bytes()

        doc = fastkml.kml.KML.parse(empty_placemark)
        diff = xmldiff(doc.to_string(), expected)

        assert diff == []
        assert fastkml.validator.validate(file_to_validate=empty_placemark)
        assert fastkml.validator.validate(element=doc.etree_element())

    def test_model_relative_target(self) -> None:
        """
        A Placemark with a Model geometry, nested two Documents deep.

        Pinned diff is just int->float Location coordinate reformatting
        ("1" -> "1.0").
        """
        model_doc = KMLFILEDIR / "models" / "model_relative_target.kml"
        expected = model_doc.read_bytes()

        doc = fastkml.kml.KML.parse(model_doc)
        diff = xmldiff(doc.to_string(), expected)

        assert diff == [
            actions.UpdateTextIn(
                node="/*/*/*/*[2]/*/*[2]/*[1]",
                text="1",
                oldtext="1.0",
            ),
            actions.UpdateTextIn(
                node="/*/*/*/*[2]/*/*[2]/*[2]",
                text="1",
                oldtext="1.0",
            ),
            actions.UpdateTextIn(
                node="/*/*/*/*[2]/*/*[2]/*[3]",
                text="1",
                oldtext="1.0",
            ),
        ]
        assert fastkml.validator.validate(file_to_validate=model_doc)
        assert fastkml.validator.validate(element=doc.etree_element())
