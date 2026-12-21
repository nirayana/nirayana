/* SPDX-License-Identifier: MIT */
#ifndef NIRAYANA_BRIDGE_H
#define NIRAYANA_BRIDGE_H
void nirayana_orientation(double first, double second, int nutation,
                          double *matrix, double *obliquity);
double nirayana_precession(double first, double second);
void nirayana_sidereal_context(double uta, double utb, double tta, double ttb,
                               double *gast, double *obliquity, double *longitude);
void nirayana_event_context(double uta, double utb, double tta, double ttb,
                             double *matrix, double *gast);
#endif
