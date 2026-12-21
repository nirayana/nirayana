/* SPDX-License-Identifier: MIT */
#include "bridge.h"
#include "erfa.h"

static void orientation(double first, double second, int nutation,
                        double *matrix, double *obliquity, double *nutation_longitude) {
    double gamma, phi, psi, epsilon, longitude = 0.0, tilt = 0.0, rotation[3][3];
    eraPfw06(first, second, &gamma, &phi, &psi, &epsilon);
    if (nutation) eraNut06a(first, second, &longitude, &tilt);
    eraFw2m(gamma, phi, psi + longitude, epsilon + tilt, rotation);
    *obliquity = epsilon + tilt;
    *nutation_longitude = longitude;
    for (int row = 0; row < 3; row++)
        for (int column = 0; column < 3; column++)
            matrix[3*row + column] = rotation[row][column];
}

void nirayana_orientation(double first, double second, int nutation,
                          double *matrix, double *obliquity) {
    double longitude;
    orientation(first, second, nutation, matrix, obliquity, &longitude);
}

double nirayana_precession(double first, double second) {
    double values[16];
    eraP06e(first, second, &values[0], &values[1], &values[2], &values[3],
            &values[4], &values[5], &values[6], &values[7], &values[8],
            &values[9], &values[10], &values[11], &values[12], &values[13],
            &values[14], &values[15]);
    return values[12];
}

void nirayana_sidereal_context(double uta, double utb, double tta, double ttb,
                               double *gast, double *obliquity, double *longitude) {
    double flat[9], matrix[3][3];
    orientation(tta, ttb, 1, flat, obliquity, longitude);
    for (int row = 0; row < 3; row++)
        for (int column = 0; column < 3; column++)
            matrix[row][column] = flat[3*row + column];
    *gast = eraGst06(uta, utb, tta, ttb, matrix);
}

void nirayana_event_context(double uta, double utb, double tta, double ttb,
                             double *flat, double *gast) {
    double epsilon, longitude, matrix[3][3];
    orientation(tta, ttb, 1, flat, &epsilon, &longitude);
    for (int row = 0; row < 3; row++)
        for (int column = 0; column < 3; column++)
            matrix[row][column] = flat[3*row + column];
    *gast = eraGst06(uta, utb, tta, ttb, matrix);
}
