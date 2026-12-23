// SPDX-License-Identifier: MIT

/** Base class of every error this package throws deliberately. */
export class NirayanaError extends Error {
  override readonly name: string = 'NirayanaError';
}

/** An invalid calendar field or unsupported Julian date. */
export class CalendarError extends NirayanaError {
  override readonly name: string = 'CalendarError';
}

/** An invalid time model or unsupported time conversion. */
export class TimeError extends NirayanaError {
  override readonly name: string = 'TimeError';
}

/** Base error for malformed files or unavailable geometric states. */
export class SPKError extends NirayanaError {
  override readonly name: string = 'SPKError';
}

/** The DAF file or one of its records is invalid. */
export class InvalidSPKError extends SPKError {
  override readonly name: string = 'InvalidSPKError';
}

/** A file representation, data type or frame is unsupported. */
export class UnsupportedSPKError extends SPKError {
  override readonly name: string = 'UnsupportedSPKError';
}

/** No segment supplies the requested body and time. */
export class SPKCoverageError extends SPKError {
  override readonly name: string = 'SPKCoverageError';
}

/** The target and center cannot be connected. */
export class SPKPathError extends SPKError {
  override readonly name: string = 'SPKPathError';
}

/** An invalid position convention or undefined direction. */
export class PositionError extends NirayanaError {
  override readonly name: string = 'PositionError';
}

/** Invalid chart-orientation inputs. */
export class AngleError extends NirayanaError {
  override readonly name: string = 'AngleError';
}

/** The geographic poles do not define a unique chart orientation. */
export class PolarLocationError extends AngleError {
  override readonly name: string = 'PolarLocationError';
}

/** No numerically determinate, strictly rising ecliptic point exists. */
export class UndefinedAscendantError extends AngleError {
  override readonly name: string = 'UndefinedAscendantError';
}

/** Invalid event options or failed numerical search. */
export class EventError extends NirayanaError {
  override readonly name: string = 'EventError';
}

/** Invalid eclipse convention or failed extremum refinement. */
export class EclipseError extends NirayanaError {
  override readonly name: string = 'EclipseError';
}
