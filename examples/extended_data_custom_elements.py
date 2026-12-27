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

config.NAME_SPACES["camp"] = "{http://campsites.com}"
config.register_namespaces(camp="http://campsites.com")


class CampElement(_XMLObject):
    """A campsite element with a text value."""

    _default_nsid = "camp"

    def __init__(
        self,
        ns: str | None = None,
        name_spaces: dict[str, str] | None = None,
        *,
        text: str | None = None,
        **kwargs: Any,
    ) -> None:
        """Initialize the element."""
        super().__init__(ns=ns, name_spaces=name_spaces, **kwargs)
        self.text = text

    def __bool__(self) -> bool:
        """Only write the element if it has a value."""
        return bool(self.text)


# The class name is the tag name of the element.
class number(CampElement):  # noqa: N801
    """``<camp:number>``."""


class parkingSpaces(CampElement):  # noqa: N801
    """``<camp:parkingSpaces>``."""


for cls in (number, parkingSpaces):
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

placemark = Placemark(
    name="CampsiteData",
    extended_data=ExtendedData(
        camp_number=number(text="14"),
        camp_parkingSpaces=parkingSpaces(text="2"),
    ),
)
document = KML(features=[Document(features=[placemark])]).to_string(prettyprint=True)
print(document)

# Convert the custom elements into a KML Schema and SchemaData.
parsed = KML.from_string(document)
kml_document = find(parsed, of_type=Document)
assert kml_document is not None  # noqa: S101

field_names = ("number", "parkingSpaces")
kml_document.schemata.append(
    Schema(
        id="campsite",
        name="Campsite",
        fields=[SimpleField(name=name, type_=DataType.int_) for name in field_names],
    ),
)

for feature in kml_document.features:
    extended_data = getattr(feature, "extended_data", None)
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
