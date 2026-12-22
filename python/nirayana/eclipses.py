# SPDX-License-Identifier: MIT
"""DE440 global shadow geometry; catalogue data is never used at runtime."""
from dataclasses import dataclass
import math
from .calendar import JulianDate
from .time import Instant, ConstantDeltaT, DefaultDeltaT
from .positions import (dot, norm, unit, subtract,
                        sample_context, direction, PositionOptions, AU_KM)
from .ayanamsa import Ayanamsa, Sidereal


class EclipseError(ValueError):
    """Invalid eclipse convention or failed extremum refinement."""


@dataclass(frozen=True)
class EclipseOptions:
    shadow_enlargement: str = 'danjon'
    sun_radius_km: float = 696000.0
    earth_radius_km: float = 6378.137
    earth_flattening: float = 1.0/298.257223563
    moon_radius_km: float = 0.2725076*6378.137
    moon_umbral_radius_km: float = 0.2722810*6378.137
    danjon_factor: float = 1.01
    chauvenet_factor: float = 1.02
    lunar_mean_radius_factor: float = 0.998340
    moon_longitude_offset_arcsec: float = 0.0
    moon_latitude_offset_arcsec: float = 0.0
    scan_step_days: float = 2.0
    time_tolerance_seconds: float = 0.001

    def __post_init__(self):
        if self.shadow_enlargement not in ('danjon','chauvenet'):
            raise EclipseError('shadow_enlargement must be danjon or chauvenet')
        for name in self.__dataclass_fields__:
            if name == 'shadow_enlargement':
                continue
            value = getattr(self,name)
            if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value):
                raise EclipseError(f'{name} must be finite')
        if not (600000 <= self.sun_radius_km <= 800000 and 6000 <= self.earth_radius_km <= 7000
                and 1500 <= self.moon_radius_km <= 2000 and 1500 <= self.moon_umbral_radius_km <= 2000
                and 0 <= self.earth_flattening <= 0.01):
            raise EclipseError('invalid eclipse radii or flattening')
        if not (1 <= self.danjon_factor <= 1.05 and 1 <= self.chauvenet_factor <= 1.05
                and 0.99 <= self.lunar_mean_radius_factor <= 1):
            raise EclipseError('invalid lunar shadow factors')
        if max(abs(self.moon_longitude_offset_arcsec),abs(self.moon_latitude_offset_arcsec)) > 10:
            raise EclipseError('centre offsets must be within 10 arcseconds')
        if not 0.25 <= self.scan_step_days <= 2 or not 0.0001 <= self.time_tolerance_seconds <= 0.01:
            raise EclipseError('scan step must be 0.25..2 days; time tolerance 0.0001..0.01 seconds')


@dataclass(frozen=True)
class Eclipse:
    body: str
    kind: str
    time: Instant


def tt_seconds(date):
    return (float(date.day_number)-2451545.0-0.5)*86400.0 + date.hour*3600.0


def tt_date(seconds):
    day = math.floor(seconds/86400.0)
    return JulianDate(2451545+day,12.0).adding_seconds(seconds-day*86400.0)


def instant_from_tt(date, model):
    return Instant.from_tt(date,model)


def root(function, a, b, tolerance):
    fa,fb = function(a),function(b)
    if fa == 0: return a
    if fb == 0: return b
    if fa*fb > 0: raise EclipseError('extremum is not bracketed')
    for _ in range(80):
        c = (a+b)/2.0
        if b-a <= tolerance: return c
        fc = function(c)
        if fc == 0: return c
        if fa*fc <= 0: b = c
        else: a,fa = c,fc
    raise EclipseError('eclipse refinement did not converge')


def minimum(function, a, b, tolerance=0.01):
    ratio = (math.sqrt(5.0)-1.0)/2.0
    c,d = b-ratio*(b-a),a+ratio*(b-a)
    fc,fd = function(c),function(d)
    for _ in range(100):
        if b-a <= tolerance: return (a+b)/2.0
        if fc < fd:
            b,d,fd = d,c,fc
            c = b-ratio*(b-a); fc = function(c)
        else:
            a,c,fc = c,d,fd
            d = a+ratio*(b-a); fd = function(d)
    raise EclipseError('track refinement did not converge')


class Geometry:
    """Call-local conventions and exact samples; no global caches."""
    def __init__(self, ephemeris, options):
        self.ephemeris,self.options = ephemeris,options
        self.position_options = PositionOptions(frame='equatorial',equinox='mean_of_date',solar_deflection=False)
        self.definition = Sidereal(Ayanamsa('tropical'))

    def phase(self, seconds):
        # A fixed J2000 ecliptic brackets each new and full Moon independently.
        instant = Instant(tt_date(seconds),ConstantDeltaT(0))
        m = self.ephemeris.state(301,399,at=instant).position
        s = self.ephemeris.state(10,399,at=instant).position
        import erfa
        epsilon = float(erfa.obl06(2451545.0,0.0))
        my,sy = math.cos(epsilon)*m[1]+math.sin(epsilon)*m[2],math.cos(epsilon)*s[1]+math.sin(epsilon)*s[2]
        return m[0]*sy-my*s[0],dot(m,s)

    def vectors(self, seconds):
        instant = Instant(tt_date(seconds),ConstantDeltaT(0))
        context = sample_context(self.ephemeris,('sun','moon'),instant,self.position_options,self.definition)
        vectors=[]
        for body in ('sun','moon'):
            lon,lat,distance = direction(self.ephemeris,body,context,self.position_options)
            lon,lat = lon*(math.pi/180.0),lat*(math.pi/180.0)
            vector = (math.cos(lat)*math.cos(lon),math.cos(lat)*math.sin(lon),math.sin(lat))
            if body == 'moon' and (self.options.moon_longitude_offset_arcsec or self.options.moon_latitude_offset_arcsec):
                # Apply explicit offsets in mean ecliptic coordinates, then restore equatorial.
                import erfa
                epsilon = float(erfa.obl06(*instant.tt.parts))
                ce,se = math.cos(epsilon),math.sin(epsilon)
                x,y,z = vector[0],ce*vector[1]+se*vector[2],-se*vector[1]+ce*vector[2]
                lon = math.atan2(y,x)+self.options.moon_longitude_offset_arcsec*(math.pi/648000.0)
                lat = math.atan2(z,math.sqrt(x*x+y*y))+self.options.moon_latitude_offset_arcsec*(math.pi/648000.0)
                x,y,z = math.cos(lat)*math.cos(lon),math.cos(lat)*math.sin(lon),math.sin(lat)
                vector = (x,ce*y-se*z,se*y+ce*z)
            vectors.append(tuple(x*(distance*AU_KM) for x in vector))
        return vectors

    def shadow(self, seconds, body):
        sun,moon = self.vectors(seconds)
        axis = unit(subtract(moon,sun)) if body == 'solar' else unit(sun)
        along = dot(moon,axis)
        offset = tuple(moon[i]-along*axis[i] for i in range(3))
        return sun,moon,axis,along,offset

    def objective(self, seconds, body):
        offset = self.shadow(seconds,body)[4]
        return dot(offset,offset)

    def ellipsoid(self, seconds):
        sun,moon,axis,along,offset = self.shadow(seconds,'solar')
        o=self.options
        a,b = o.earth_radius_km,o.earth_radius_km*(1-o.earth_flattening)
        def q(v,w): return (v[0]*w[0]+v[1]*w[1])/(a*a)+v[2]*w[2]/(b*b)
        aa,bb,cc = q(axis,axis),q(offset,axis),q(offset,offset)-1.0
        discriminant=bb*bb-aa*cc
        near = (-bb-math.sqrt(max(0.0,discriminant)))/aa
        path = -along+near
        separation=norm(subtract(sun,moon))
        slope = (o.sun_radius_km-o.moon_umbral_radius_km)/separation
        umbra = (o.moon_umbral_radius_km-path*slope)/math.sqrt(1.0-slope*slope)
        return discriminant,umbra

    def classify(self, seconds, body):
        o=self.options
        sun,moon,axis,along,offset = self.shadow(seconds,body)
        distance=norm(offset)
        if body == 'lunar':
            lunar_distance,solar_distance = norm(moon),norm(sun)
            pm,ps,ss = math.asin(o.earth_radius_km/lunar_distance),math.asin(o.earth_radius_km/solar_distance),math.asin(o.sun_radius_km/solar_distance)
            base = o.danjon_factor*pm if o.shadow_enlargement == 'danjon' else o.lunar_mean_radius_factor*pm
            pen,umb = base+ss+ps,base-ss+ps
            if o.shadow_enlargement == 'chauvenet': pen,umb = pen*o.chauvenet_factor,umb*o.chauvenet_factor
            angular = math.asin(distance/lunar_distance)
            limb = math.asin(o.moon_radius_km/lunar_distance)
            if angular > pen+limb: return None
            if angular > umb+limb: return 'penumbral'
            return 'total' if angular <= umb-limb else 'partial'
        # Radial boundary of the projected oblate ellipsoid in the fundamental plane.
        a,b = o.earth_radius_km,o.earth_radius_km*(1-o.earth_flattening)
        polar_projection = math.sqrt(max(0.0,1.0-axis[2]*axis[2]))
        cosine = offset[2]/(distance*polar_projection) if distance and polar_projection else 0.0
        minor = math.sqrt(a*a*axis[2]*axis[2]+b*b*polar_projection*polar_projection)
        radius = 1.0/math.sqrt((1.0-cosine*cosine)/(a*a)+cosine*cosine/(minor*minor))
        separation=norm(subtract(sun,moon))
        pen_slope=(o.sun_radius_km+o.moon_radius_km)/separation
        pen=(o.moon_radius_km-along*pen_slope)/math.sqrt(1.0-pen_slope*pen_slope)
        if distance > radius+pen: return None
        disc,umbra=self.ellipsoid(seconds)
        if disc < 0:
            # Finite umbra/antumbra can graze Earth even with no central track.
            return ('total' if umbra >= 0 else 'annular') if distance <= radius+abs(umbra) else 'partial'
        if abs(umbra) > 100.0:
            # Earth surface range is < 14000 km; its cone-radius change is < 75 km.
            return 'total' if umbra > 0 else 'annular'
        contact = lambda t: self.ellipsoid(t)[0]
        left,right=seconds-21600.0,seconds+21600.0
        begin=root(contact,left,seconds,0.001)
        end=root(contact,seconds,right,0.001)
        values=[self.ellipsoid(begin)[1],self.ellipsoid(end)[1]]
        # Refine extrema on each of eight track subintervals, including endpoints.
        for sign in (-1.0,1.0):
            f=lambda t: sign*self.ellipsoid(t)[1]
            grid=[begin+(end-begin)*i/8.0 for i in range(9)]
            samples=[f(t) for t in grid]
            values.extend(sign*x for x in samples)
            for i in range(1,8):
                if samples[i] <= samples[i-1] and samples[i] <= samples[i+1]:
                    values.append(sign*f(minimum(f,grid[i-1],grid[i+1])))
        if min(values) < 0 < max(values): return 'hybrid'
        return 'total' if max(values) >= 0 else 'annular'


def eclipses(ephemeris, start, end, *, body=None, options=None, delta_t=None):
    """Enumerate solar, lunar or both kinds in the TT-ordered interval (start,end]."""
    if not isinstance(start,Instant) or not isinstance(end,Instant): raise EclipseError('start and end must be Instant values')
    if body not in (None,'solar','lunar'): raise EclipseError('body must be solar, lunar or None')
    options=EclipseOptions() if options is None else options
    if not isinstance(options,EclipseOptions): raise EclipseError('options must be EclipseOptions')
    first,last=tt_seconds(start.tt),tt_seconds(end.tt)
    if last < first: raise EclipseError('end must not precede start')
    ephemeris.coverage.require(start,end)
    if first == last: return []
    model=DefaultDeltaT() if delta_t is None else delta_t
    geometry=Geometry(ephemeris,options)
    step=options.scan_step_days*86400.0
    support=next((a,b) for a,b in ephemeris.coverage.intervals if a <= tt_seconds(start.tdb) <= tt_seconds(end.tdb) <= b)
    # Two-day padding catches maxima whose longitude syzygy lies outside the request.
    low=max(math.floor((first-2*86400)/step)*step,support[0]+1000.0)
    high=min(math.ceil((last+2*86400)/step)*step,support[1]-1000.0)
    if low > first or high < last:
        from .spk import SPKCoverageError
        raise SPKCoverageError('eclipse search requires a 1000-second margin inside kernel coverage')
    results=[]
    a=low; fa=geometry.phase(a)[0]
    while a < high:
        index=math.floor(a/step); b=(index+1)*step
        # A multiple of the step can divide to just below its index; skip on, or the scan never advances.
        if b <= a: b=(index+2)*step
        b=min(b,high)
        fb=geometry.phase(b)[0]
        if fa*fb < 0 or fa == 0:
            center=root(lambda t: geometry.phase(t)[0],a,b,60.0)
            kind='solar' if geometry.phase(center)[1] > 0 else 'lunar'
            if body is None or body == kind:
                if geometry.objective(center,kind) < 20000.0**2:
                    derivative=lambda t: geometry.objective(t+10.0,kind)-geometry.objective(t-10.0,kind)
                    peak=root(derivative,max(support[0]+1010.0,a-86400),min(support[1]-1010.0,b+86400),options.time_tolerance_seconds)
                    # Canonical centisecond output makes repeated next-after calls stable.
                    peak=math.floor(peak*100.0+0.5)/100.0
                    date=tt_date(peak)
                    if (start.tt.day_number,start.tt.hour) < (date.day_number,date.hour) <= (end.tt.day_number,end.tt.hour):
                        classification=geometry.classify(peak,kind)
                        if classification is not None:
                            results.append(Eclipse(kind,classification,instant_from_tt(date,model)))
        a,fa=b,fb
    return results


def next_eclipse(ephemeris, after, body, *, window_days=370.0, options=None, delta_t=None):
    if not isinstance(after,Instant): raise EclipseError('after must be an Instant')
    if isinstance(window_days,bool) or not isinstance(window_days,(int,float)) or not math.isfinite(window_days) or window_days <= 0 or not math.isfinite(window_days*86400.0):
        raise EclipseError('window_days must be positive and finite with a finite duration')
    model=ConstantDeltaT(after.delta_t_seconds) if delta_t is None else delta_t
    end=Instant(after.ut.adding_seconds(window_days*86400.0),model)
    values=eclipses(ephemeris,after,end,body=body,options=options,delta_t=model)
    return values[0] if values else None
