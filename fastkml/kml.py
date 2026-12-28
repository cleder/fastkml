# Copyright (C) 2012-2024 Christian Ledermann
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
KML is an open standard officially named the OpenGIS KML Encoding Standard (OGC KML).

It is maintained by the Open Geospatial Consortium, Inc. (OGC).
The complete specification for OGC KML can be found at
http://www.opengeospatial.org/standards/kml/.

The complete XML schema for KML is located at
http://schemas.opengis.net/kml/.

"""

import logging
import zipfile
from collections.abc import Iterable
from pathlib import Path
from typing import IO
from typing import Any
from typing import AnyStr
from typing import Self
from typing import cast

from fastkml import config
from fastkml import validator
from fastkml.base import _XMLObject
from fastkml.containers import Document
from fastkml.containers import Folder
from fastkml.enums import Verbosity
from fastkml.features import NetworkLink
from fastkml.features import Placemark
from fastkml.helpers import xml_subelement_list
from fastkml.helpers import xml_subelement_list_kwarg
from fastkml.network_link_control import NetworkLinkControl
from fastkml.overlays import GroundOverlay
from fastkml.overlays import PhotoOverlay
from fastkml.overlays import ScreenOverlay
from fastkml.registry import RegistryItem
from fastkml.registry import registry
from fastkml.types import Element

logger = logging.getLogger(__name__)

kml_children = (
    Folder
    | Document
    | Placemark
    | GroundOverlay
    | PhotoOverlay
    | ScreenOverlay
    | NetworkLink
    | NetworkLinkControl
)


def parse_and_validate(
    file: Path | str | IO[AnyStr],
    strict: bool,
    validate: bool | None,
) -> Element:
    """
    Parse and validate a KML file using a rich etree backend (lxml or pyuppsala).

    Args:
    ----
        file: The file to parse.
            Can be a file path (str or Path), or a file-like object.
        strict (bool): Whether to enforce strict parsing rules.
        validate (Optional[bool]): Whether to validate the file against the schema.

    Returns:
    -------
        Element: The root element of the parsed KML file.

    Raises:
    ------
        TypeError: If neither lxml nor another compatible backend is available.

    """
    if strict and validate is None:
        validate = True
    try:
        parser = config.etree.XMLParser(huge_tree=True, recover=True)
    except NotImplementedError:
        # Some backends (e.g. pyuppsala) don't support recover-mode parsing.
        parser = config.etree.XMLParser(huge_tree=True)
    tree = config.etree.parse(file, parser=parser)
    root = tree.getroot()
    if validate:
        validator.validate(element=root)
    return root


class KML(_XMLObject):
    """represents a KML File."""

    _default_nsid = config.KML

    features: list[kml_children]
    ns: str

    def __init__(
        self,
        ns: str | None = None,
        name_spaces: dict[str, str] | None = None,
        features: Iterable[kml_children] | None = None,
        **kwargs: Any,
    ) -> None:
        """
        Leave the namespace (ns) empty ('') if the 'kml:' prefix is undesired.

        Note that all child elements like Document or Placemark need
        to be initialized with empty namespace as well in this case.
        """
        super().__init__(
            ns=ns,
            name_spaces=name_spaces,
            **kwargs,
        )
        self.features = list(features) if features is not None else []

    def __repr__(self) -> str:
        """Create a string (c)representation for KML."""
        return (
            f"{self.__class__.__module__}.{self.__class__.__name__}("
            f"ns={self.ns!r}, "
            f"name_spaces={self.name_spaces!r}, "
            f"features={self.features!r}, "
            f"**{self._get_splat()!r},"
            ")"
        )

    @classmethod
    def get_tag_name(cls) -> str:
        """Return the tag name."""
        return cls.__name__.lower()

    def etree_element(
        self,
        precision: int | None = None,
        verbosity: Verbosity = Verbosity.normal,
    ) -> Element:
        """
        Return an Element object representing the KML element.

        Args:
            precision (Optional[int]): The precision used for floating-point values.
            verbosity (Verbosity): The verbosity level for generating the KML element.

        Returns:
            Element: The etree Element object representing the KML element.

        """
        # self.ns may be empty, which leads to unprefixed kml elements.
        # However, in this case the xlmns should still be mentioned on the kml
        # element, just without prefix.
        if not self.ns:
            root = config.etree.Element(
                f"{self.ns}{self.get_tag_name()}",
            )
            root.set("xmlns", config.KMLNS[1:-1])
        elif config.etree.__name__ != "xml.etree.ElementTree":
            # lxml and lxml-compatible backends (e.g. pyuppsala) support a
            # `None` key in `nsmap` to declare a default namespace; the
            # stdlib's `Element` doesn't accept `nsmap` at all. lxml-stubs'
            # `_NSMapArg` doesn't model this.
            root = config.etree.Element(
                f"{self.ns}{self.get_tag_name()}",
                nsmap={None: self.ns[1:-1]},  # type: ignore[dict-item]
            )
        else:
            root = config.etree.Element(
                f"{self.ns}{self.get_tag_name()}",
            )
        xml_subelement_list(
            obj=self,
            element=root,
            attr_name="features",
            node_name="",
            precision=precision,
            verbosity=verbosity,
            default=None,
        )
        return root

    def append(
        self,
        kmlobj: kml_children,
    ) -> None:
        """Append a feature."""
        self.features.append(kmlobj)

    @classmethod
    def parse(
        cls,
        file: Path | str | IO[AnyStr],
        *,
        ns: str | None = None,
        name_spaces: dict[str, str] | None = None,
        strict: bool = True,
        validate: bool | None = None,
    ) -> Self:
        """
        Parse a KML file and return a KML object.

        Args:
            file: The file to parse. Can be a file path or a file-like object.

        Keyword Args:
            ns (Optional[str]): The namespace of the KML file.
              If not provided, it will be inferred from the root element.
            name_spaces (Optional[Dict[str, str]]): Additional namespaces.
            strict (bool): Whether to enforce strict parsing rules. Defaults to True.
            validate (Optional[bool]): Whether to validate the file against the schema.

        Returns:
        -------
            KML object: The parsed KML object.

        """
        try:
            root = parse_and_validate(file, strict, validate)
        except TypeError:
            root = config.etree.parse(file).getroot()
        if ns is None:
            # lxml-stubs declares `_Element.tag` with a legacy type comment
            # that pyrefly doesn't resolve to `str`.
            tag = cast("str", root.tag)
            ns = tag[:-3] if tag.endswith("kml") else ""
        name_spaces = name_spaces or {}
        if ns:
            name_spaces["kml"] = ns
        name_spaces = {**config.NAME_SPACES, **name_spaces}
        return cls.class_from_element(
            ns=ns,
            name_spaces=name_spaces,
            strict=strict,
            element=root,
        )

    def write(
        self,
        file_path: Path,
        *,
        prettyprint: bool = True,
        precision: int | None = None,
        verbosity: Verbosity = Verbosity.normal,
    ) -> None:
        """
        Write KML to a file.

        Args:
            file_path: The file name where to save the file.
                Can be any string value
            prettyprint (bool): default=True
                Whether to pretty print the XML.
            precision (Optional[int]): The precision used for floating-point values.
            verbosity (Verbosity): The verbosity level for generating the KML element.

        """
        element = self.etree_element(precision=precision, verbosity=verbosity)

        try:
            xml_content = config.etree.tostring(
                element,
                encoding="unicode",
                pretty_print=prettyprint,
            )
        except TypeError:
            xml_content = config.etree.tostring(
                element,
                encoding="unicode",
            )

        if file_path.suffix == ".kmz":
            with zipfile.ZipFile(file_path, "w", zipfile.ZIP_DEFLATED) as kmz:
                kmz.writestr("doc.kml", xml_content)
        else:
            with file_path.open("w", encoding="UTF-8") as file:
                file.write(xml_content)


registry.register(
    KML,
    RegistryItem(
        ns_ids=("kml",),
        # NetworkLinkControl must come first: xml_subelement_list_kwarg groups
        # parsed children by class in this tuple's order rather than preserving
        # document order, and the XSD's KmlType requires NetworkLinkControl
        # (at most one) before the root feature (at most one) regardless of
        # how they were ordered in the source document.
        classes=(
            NetworkLinkControl,
            Document,
            Folder,
            Placemark,
            GroundOverlay,
            PhotoOverlay,
            ScreenOverlay,
            NetworkLink,
        ),
        node_name=(
            "NetworkLinkControl,Document,Folder,Placemark,GroundOverlay,"
            "PhotoOverlay,ScreenOverlay,NetworkLink"
        ),
        attr_name="features",
        get_kwarg=xml_subelement_list_kwarg,
        set_element=xml_subelement_list,
    ),
)


__all__ = [
    "KML",
]
