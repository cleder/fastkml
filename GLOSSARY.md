# FastKML

The language of reading and writing KML documents.

## Language

**Track**: The path of an object through time, as a sequence of positions.

**Position**: One point in time on a Track: a time, an optional coordinate at that time, an optional angle (heading, tilt, roll) and the matching array values.
A missing coordinate or angle means there is no data for that time.
_Avoid_: Slot, sample, track point
