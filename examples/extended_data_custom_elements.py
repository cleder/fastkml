"""Read custom XML elements in ``ExtendedData`` and convert them to ``SchemaData``."""

from typing import Any

from fastkml import KML
from fastkml import Document
from fastkml import ExtendedData
from fastkml import Placemark
from fastkml import Schema
from fastkml import SchemaData
from fastkml import SimpleData
from fastkml import SimpleField
from fastkml import config
from fastkml.base import _XMLObject
from fastkml.enums import DataType
from fastkml.helpers import node_text
from fastkml.helpers import node_text_kwarg
from fastkml.helpers import xml_subelement
from fastkml.helpers import xml_subelement_kwarg
from fastkml.registry import RegistryItem
from fastkml.registry import registry
from fastkml.utils import find
from fastkml.utils import find_all

config.NAME_SPACES["camp"] = "{http://campsites.com}"
# Keep the camp: prefix when the document is written again.
config.register_namespaces(camp="http://campsites.com")

# https://developers.google.com/kml/documentation/extendeddata
SAMPLE = """<kml xmlns="http://www.opengis.net/kml/2.2">
  <Document>
    <name>ExtendedData Test</name>
    <Placemark>
      <name>CampsiteData</name>
      <ExtendedData xmlns:camp="http://campsites.com">
        <camp:number>14</camp:number>
        <camp:parkingSpaces>2</camp:parkingSpaces>
        <camp:tentSites>4</camp:tentSites>
      </ExtendedData>
      <Point>
        <coordinates>-114.041,53.7199</coordinates>
      </Point>
    </Placemark>
  </Document>
</kml>"""


class CampElement(_XMLObject):
    """A campsite element with a text value."""

    _default_nsid = "camp"
    text: str | None

    def __init__(
        self,
        ns: str | None = None,
        name_spaces: dict[str, str] | None = None,
        *,
        text: str | None = None,
        **kwargs: Any,
    ) -> None:
        """Initialize the element."""
        # Passing text on to the base class keeps it in repr().
        super().__init__(ns=ns, name_spaces=name_spaces, text=text, **kwargs)

    def __bool__(self) -> bool:
        """Only keep the element if it has a value."""
        return bool(self.text)


# The class name is the tag name of the element.
class number(CampElement):  # noqa: N801
    """``<camp:number>``."""


class parkingSpaces(CampElement):  # noqa: N801
    """``<camp:parkingSpaces>``."""


class tentSites(CampElement):  # noqa: N801
    """``<camp:tentSites>``."""


ELEMENTS = (number, parkingSpaces, tentSites)

for cls in ELEMENTS:
    registry.register(
        cls,
        RegistryItem(
            ns_ids=("camp",),
            attr_name="text",
            node_name=cls.__name__,
            classes=(str,),
            get_kwarg=node_text_kwarg,
            set_element=node_text,
        ),
    )
    registry.register(
        ExtendedData,
        RegistryItem(
            ns_ids=("camp",),
            attr_name=f"camp_{cls.__name__}",
            node_name=cls.__name__,
            classes=(cls,),
            get_kwarg=xml_subelement_kwarg,
            set_element=xml_subelement,
        ),
    )

# Parse the document, the registrations have to be in place before this.
parsed = KML.from_string(SAMPLE)
kml_document = find(parsed, of_type=Document)
if kml_document is None:
    msg = "The KML has no Document to hold the Schema"
    raise ValueError(msg)

# Read the values. find_all also finds the placemarks inside folders.
for feature in find_all(kml_document, of_type=Placemark):
    for cls in ELEMENTS:
        element = getattr(feature.extended_data, f"camp_{cls.__name__}", None)
        if element:
            print(f"{feature.name}: {cls.__name__} = {element.text}")

# Optionally, convert the custom elements into a KML Schema and SchemaData.
field_names = [cls.__name__ for cls in ELEMENTS]
kml_document.schemata.append(
    Schema(
        id="campsite",
        name="Campsite",
        fields=[SimpleField(name=name, type_=DataType.int_) for name in field_names],
    ),
)

for feature in find_all(kml_document, of_type=Placemark):
    extended_data = feature.extended_data
    if extended_data is None:
        continue
    data = []
    for name in field_names:
        # camp_* are added to ExtendedData by the registry.register() calls above.
        element = getattr(extended_data, f"camp_{name}", None)
        if element:
            data.append(SimpleData(name=name, value=element.text))
            setattr(extended_data, f"camp_{name}", None)
    if data:
        extended_data.elements.append(SchemaData(schema_url="#campsite", data=data))

print(parsed.to_string(prettyprint=True))
