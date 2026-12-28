# Working with KML Files

Import the necessary modules:

```pycon
>>> from fastkml.utils import find, find_all
>>> from fastkml import KML
>>> from fastkml import Placemark, Point, StyleUrl, Style
>>> from typing import Dict, Any, Optional, Iterable

```

Open a KML file:

```pycon
>>> k = KML.parse("docs/Document-clean.kml")

```

Extract all placemarks and print their geometries.
The function `find_all` recursively searches a KML document for elements of a specific type and returns an iterator of all matching elements found in the document tree.

```pycon
>>> placemarks = list(find_all(k, of_type=Placemark))
>>> for p in placemarks:
...     print(p.geometry)  # doctest: +ELLIPSIS
...
POINT Z (-123.1097 49.2774 0.0)
POINT Z (-123.93563168 49.16716103 5.0)
POLYGON Z ((-123.940449937288 49.16927524669021 17.0, ...

```

We could also search for all Points, which will also return the Points inside the `MultiGeometries`.

```pycon
>>> pts = list(find_all(k, of_type=Point))
>>> for point in pts:
...     print(point.geometry)
...
POINT Z (-123.1097 49.2774 0.0)
POINT Z (-123.93563168 49.16716103 5.0)
POINT Z (-123.028369 49.26107900000001 0.0)
POINT Z (-123.3215766 49.2760338 0.0)
POINT Z (-123.2643704 49.3301853 0.0)
POINT Z (-123.2477084 49.2890857 0.0)
POINT Z (8.23 46.707 0.0)

```

`find_all` can also search for arbitrary elements by their attributes, by passing the attribute name and value as keyword arguments.

````{note}
`find` is a shortcut for `find_all` that returns the first element found, which is useful when we know there is only one element that matches the search criteria.
````

```pycon
>>> pm = find(k, name="Vancouver Film Studios")
>>> pm.name
'Vancouver Film Studios'
>>> pm.get_tag_name()
'Placemark'
>>> find(k, href="http://www.vancouverfilmstudios.com/")  # doctest: +ELLIPSIS
fastkml.atom.Link(ns=...

```

We can also use `find` to get the parent of the element we found:

```pycon
>>> a_link = find(k, href="http://www.vancouverfilmstudios.com/")
>>> find(k, atom_link=a_link)  # doctest: +ELLIPSIS
fastkml.features.Placemark(ns=...

```

For more targeted searches, we can combine multiple search criteria:

```pycon
>>> style_url = StyleUrl(url="#khStyle712")
>>> pm = find(k, of_type=Placemark, name="HBC Bastion", style_url=style_url)
>>> pm.geometry
Point(-123.93563168, 49.16716103, 5.0)
>>> pm.style_url.url
'#khStyle712'
>>> pm.name
'HBC Bastion'

```

## Extending FastKML

FastKML is designed to be easily extended.
For example, we can add a new object to KML by subclassing `fastkml.base._XMLObject` or `fastkml.kml_base._BaseObject` and defining the new element's tag name and attributes.
The `<gx:CascadingStyle>` is an undocumented element that is created in Google Earth Web that is unsupported by Google Earth Pro, we want to transform it into a supported element.

```pycon
>>> from fastkml.kml_base import _BaseObject
>>> from fastkml import config
>>> class CascadingStyle(_BaseObject):
...     _default_nsid = config.GX
...     def __init__(
...         self,
...         ns: Optional[str] = None,
...         name_spaces: Optional[Dict[str, str]] = None,
...         id: Optional[str] = None,
...         target_id: Optional[str] = None,
...         style: Optional[Style] = None,
...         **kwargs: Any,
...     ) -> None:
...         self.style = style
...         super().__init__(
...             ns=ns,
...             name_spaces=name_spaces,
...             id=id,
...             target_id=target_id,
...             **kwargs,
...         )
...

```

We need to register the attributes of the KML object to be able to parse it:

```pycon
>>> from fastkml.registry import RegistryItem, registry
>>> from fastkml.helpers import xml_subelement, xml_subelement_kwarg
>>> registry.register(
...     CascadingStyle,
...     RegistryItem(
...         ns_ids=("kml", ""),
...         attr_name="style",
...         node_name="Style",
...         classes=(Style,),
...         get_kwarg=xml_subelement_kwarg,
...         set_element=xml_subelement,
...     ),
... )

```

And register the new element with the KML Document object:

```pycon
>>> from fastkml import Document
>>> from fastkml.helpers import xml_subelement_list, xml_subelement_list_kwarg
>>> registry.register(
...     Document,
...     RegistryItem(
...         ns_ids=("gx",),
...         attr_name="gx_cascading_style",
...         node_name="CascadingStyle",
...         classes=(CascadingStyle,),
...         get_kwarg=xml_subelement_list_kwarg,
...         set_element=xml_subelement_list,
...     ),
... )

```

The CascadingStyle object is now part of the KML document and can be accessed like any other element.

````{note}
When parsing the document we have to skip the validation by passing `validate=False` to `KML.parse` as the `gx:CascadingStyle` is not in the XSD Schema.
````

Create a new KML object and confirm that the new element is parsed correctly:

```pycon
>>> cs_kml = KML.parse("examples/gx_cascading_style.kml", validate=False)
>>> cs = find(cs_kml, of_type=CascadingStyle)
>>> cs.style  # doctest: +ELLIPSIS
fastkml.styles.Style(...

```

To be able to open the KML file in Google Earth Pro, we need to transform the CascadingStyle element into a supported Style element.
To achieve this we copy the styles into the document styles and adjust their id to match the id of the CascadingStyle.

```pycon
>>> document = find(cs_kml, of_type=Document)
>>> for cascading_style in document.gx_cascading_style:
...     kml_style = cascading_style.style
...     kml_style.id = cascading_style.id
...     document.styles.append(kml_style)
...

```

Now we can remove the CascadingStyle from the document and have a look at the result.

```pycon
>>> document.gx_cascading_style = []
>>> print(document)
<kml:Document xmlns:kml="http://www.opengis.net/kml/2.2">
  <kml:name>Test2</kml:name>
  <kml:StyleMap id="__managed_style_0D301BCC0014827EFCCB">
    <kml:Pair>
      <kml:key>normal</kml:key>
      <kml:styleUrl>#__managed_style_14CDD4276C14827EFCCB</kml:styleUrl>
    </kml:Pair>
    <kml:Pair>
      <kml:key>highlight</kml:key>
      <kml:styleUrl>#__managed_style_25EBAAC82614827EFCCB</kml:styleUrl>
    </kml:Pair>
  </kml:StyleMap>
  <kml:Style id="__managed_style_25EBAAC82614827EFCCB">
    <kml:IconStyle>
      <kml:scale>1.2</kml:scale>
      <kml:Icon>
        <kml:href>https://earth.google.com/earth/rpc/cc/icon?color=1976d2&amp;id=2000&amp;scale=4</kml:href>
      </kml:Icon>
      <kml:hotSpot x="64.0" y="128.0" xunits="pixels" yunits="insetPixels"/>
    </kml:IconStyle>
    <kml:LineStyle>
      <kml:width>24.0</kml:width>
    </kml:LineStyle>
    <kml:PolyStyle>
      <kml:color>80000000</kml:color>
    </kml:PolyStyle>
    <kml:BalloonStyle>
      <kml:displayMode>hide</kml:displayMode>
    </kml:BalloonStyle>
  </kml:Style>
  <kml:Style id="__managed_style_14CDD4276C14827EFCCB">
    <kml:IconStyle>
      <kml:Icon>
        <kml:href>https://earth.google.com/earth/rpc/cc/icon?color=1976d2&amp;id=2000&amp;scale=4</kml:href>
      </kml:Icon>
      <kml:hotSpot x="64.0" y="128.0" xunits="pixels" yunits="insetPixels"/>
    </kml:IconStyle>
    <kml:LineStyle>
      <kml:width>16.0</kml:width>
    </kml:LineStyle>
    <kml:PolyStyle>
      <kml:color>80000000</kml:color>
    </kml:PolyStyle>
    <kml:BalloonStyle>
      <kml:displayMode>hide</kml:displayMode>
    </kml:BalloonStyle>
  </kml:Style>
  <kml:Placemark id="04AFE6060F147CE66FBD">
    <kml:name>Ort1</kml:name>
    <kml:LookAt>
      <kml:longitude>10.06256752902339</kml:longitude>
      <kml:latitude>53.57036326842834</kml:latitude>
      <kml:altitude>13.96486261382906</kml:altitude>
      <kml:heading>0.0</kml:heading>
      <kml:tilt>0.0</kml:tilt>
      <kml:range>632.584179697442</kml:range>
      <kml:altitudeMode>absolute</kml:altitudeMode>
    </kml:LookAt>
    <kml:styleUrl>#__managed_style_0D301BCC0014827EFCCB</kml:styleUrl>
    <kml:Polygon>
      <kml:outerBoundaryIs>
        <kml:LinearRing>
          <kml:coordinates>10.05998904317019,53.57172202479447,10.32521244530025 10.06072970043745,53.57050957507556,13.60797686155092 10.06170365480513,53.57072597737833,13.60026817081542 10.06094034058923,53.57192922042453,10.47620396741323 10.05998904317019,53.57172202479447,10.32521244530025</kml:coordinates>
        </kml:LinearRing>
      </kml:outerBoundaryIs>
    </kml:Polygon>
  </kml:Placemark>
</kml:Document>
<BLANKLINE>

```

## Reading custom elements in ExtendedData

KML allows you to put your own XML elements directly into `ExtendedData`, as long as they have a namespace.
Google Earth preserves [this data](https://developers.google.com/kml/documentation/extendeddata#adding-arbitrary-xml-data-to-a-feature) but does not process it.
By default FastKML does not read these elements, you have to register the ones you are interested in.

This document describes a campsite:

```pycon
>>> campsite = """<kml xmlns="http://www.opengis.net/kml/2.2">
...   <Document>
...     <name>ExtendedData Test</name>
...     <Placemark>
...       <name>CampsiteData</name>
...       <ExtendedData xmlns:camp="http://campsites.com">
...         <camp:number>14</camp:number>
...         <camp:parkingSpaces>2</camp:parkingSpaces>
...         <camp:tentSites>4</camp:tentSites>
...       </ExtendedData>
...       <Point>
...         <coordinates>-114.041,53.7199</coordinates>
...       </Point>
...     </Placemark>
...   </Document>
... </kml>"""

```

Make the namespace known to FastKML, and declare a class for each element.
The class name is the tag name, `_default_nsid` is the namespace, and the value is the text of the element.

```pycon
>>> from fastkml import ExtendedData, KML, Placemark, config
>>> from fastkml.base import _XMLObject
>>> from fastkml.helpers import node_text, node_text_kwarg
>>> from fastkml.helpers import xml_subelement, xml_subelement_kwarg
>>> from fastkml.registry import RegistryItem, registry
>>> from fastkml.utils import find_all
>>> config.NAME_SPACES["camp"] = "{http://campsites.com}"
>>> config.register_namespaces(camp="http://campsites.com")  # keeps the prefix on output
>>> class CampElement(_XMLObject):
...     _default_nsid = "camp"
...     def __init__(self, ns=None, name_spaces=None, text=None, **kwargs):
...         super().__init__(ns=ns, name_spaces=name_spaces, text=text, **kwargs)
...     def __bool__(self):
...         return bool(self.text)
...
>>> class number(CampElement):
...     pass
...
>>> class parkingSpaces(CampElement):
...     pass
...
>>> class tentSites(CampElement):
...     pass
...

```

Register the text of each element, and each element as a new attribute of `ExtendedData`:

```pycon
>>> for cls in (number, parkingSpaces, tentSites):
...     registry.register(
...         cls,
...         RegistryItem(
...             ns_ids=("camp",),
...             attr_name="text",
...             node_name=cls.__name__,
...             classes=(str,),
...             get_kwarg=node_text_kwarg,
...             set_element=node_text,
...         ),
...     )
...     registry.register(
...         ExtendedData,
...         RegistryItem(
...             ns_ids=("camp",),
...             attr_name=f"camp_{cls.__name__}",
...             node_name=cls.__name__,
...             classes=(cls,),
...             get_kwarg=xml_subelement_kwarg,
...             set_element=xml_subelement,
...         ),
...     )
...

```

Now parse the document and read the values:

```pycon
>>> parsed = KML.from_string(campsite)
>>> for placemark in find_all(parsed, of_type=Placemark):
...     data = placemark.extended_data
...     print(data.camp_number.text, data.camp_parkingSpaces.text, data.camp_tentSites.text)
...
14 2 4

```

`find_all` also finds the placemarks inside folders.
An element that is not in the document has no attribute, so use `getattr(data, "camp_number", None)` if it is optional.

````{note}
Only elements you have registered are read.
Any other XML in `ExtendedData` is ignored, and is lost when you write the document again.
The registered elements are written back.
For an element that may occur more than once, use `xml_subelement_list` and `xml_subelement_list_kwarg`.
````

### Converting custom elements to SchemaData

Google Earth does not display custom elements.
To make the values visible, declare a `Schema` in the document and move them into `SchemaData`.

```pycon
>>> from fastkml import Document, Schema, SchemaData, SimpleData, SimpleField
>>> from fastkml.enums import DataType
>>> from fastkml.utils import find
>>> field_names = ["number", "parkingSpaces", "tentSites"]
>>> kml_document = find(parsed, of_type=Document)
>>> kml_document.schemata.append(
...     Schema(
...         id="campsite",
...         name="Campsite",
...         fields=[SimpleField(name=name, type_=DataType.int_) for name in field_names],
...     )
... )
>>> for placemark in find_all(kml_document, of_type=Placemark):
...     values = []
...     for name in field_names:
...         if element := getattr(placemark.extended_data, f"camp_{name}", None):
...             values.append(SimpleData(name=name, value=element.text))
...             setattr(placemark.extended_data, f"camp_{name}", None)
...     if values:
...         placemark.extended_data.elements.append(
...             SchemaData(schema_url="#campsite", data=values)
...         )
...
>>> print(parsed.to_string())
<kml xmlns="http://www.opengis.net/kml/2.2">
  <Document>
    <name>ExtendedData Test</name>
    <Schema id="campsite" name="Campsite">
      <SimpleField name="number" type="int"/>
      <SimpleField name="parkingSpaces" type="int"/>
      <SimpleField name="tentSites" type="int"/>
    </Schema>
    <Placemark>
      <name>CampsiteData</name>
      <ExtendedData>
        <SchemaData schemaUrl="#campsite">
          <SimpleData name="number">14</SimpleData>
          <SimpleData name="parkingSpaces">2</SimpleData>
          <SimpleData name="tentSites">4</SimpleData>
        </SchemaData>
      </ExtendedData>
      <Point>
        <coordinates>-114.041,53.7199</coordinates>
      </Point>
    </Placemark>
  </Document>
</kml>
<BLANKLINE>

```
