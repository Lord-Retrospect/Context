import assert from "node:assert/strict";
import {
  json2satrec,
  propagate,
  eciToGeodetic,
  gstime,
  radiansToDegrees,
} from "../vendor/satellite-js.js";

const omm = {
  OBJECT_NAME: "ISS (ZARYA)",
  OBJECT_ID: "1998-067A",
  EPOCH: "2025-03-26T05:19:34.116960",
  MEAN_MOTION: 15.00555103,
  ECCENTRICITY: 0.000583,
  INCLINATION: 51.6432,
  RA_OF_ASC_NODE: 351.4697,
  ARG_OF_PERICENTER: 130.5364,
  MEAN_ANOMALY: 329.6482,
  EPHEMERIS_TYPE: 0,
  CLASSIFICATION_TYPE: "U",
  NORAD_CAT_ID: 25544,
  ELEMENT_SET_NO: 900,
  REV_AT_EPOCH: 29935,
  BSTAR: 0.0001027,
  MEAN_MOTION_DOT: 0.000016717,
  MEAN_MOTION_DDOT: 0,
};

const satrec = json2satrec(omm);
assert.ok(satrec, "json2satrec must return a satellite record");
const date = new Date("2025-03-26T05:20:34.116Z");
const propagated = propagate(satrec, date);
assert.ok(propagated?.position, "SGP4 propagation must return an ECI position");
for (const axis of ["x", "y", "z"]) {
  assert.ok(Number.isFinite(propagated.position[axis]), `ECI ${axis} must be finite`);
}
const geodetic = eciToGeodetic(propagated.position, gstime(date));
assert.ok(Number.isFinite(radiansToDegrees(geodetic.latitude)), "Latitude must be finite");
assert.ok(Number.isFinite(radiansToDegrees(geodetic.longitude)), "Longitude must be finite");
assert.ok(Number.isFinite(geodetic.height), "Altitude must be finite");
process.stdout.write("Satellite.js OMM JSON parsing and SGP4 propagation passed.\n");
