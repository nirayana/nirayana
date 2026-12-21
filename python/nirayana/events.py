# SPDX-License-Identifier: MIT
"""Topocentric Sun/Moon horizon crossings with explicit atmospheric conventions."""
from dataclasses import dataclass
import math
from .ayanamsa import Ayanamsa, Sidereal
from .time import Instant, ConstantDeltaT, DefaultDeltaT
from .spk import StateVector
from .positions import PositionOptions, orientation, transpose, multiply, sample_context, direction, AU_KM


class EventError(ValueError):
    """Invalid event options or failed numerical search."""


def finite(value, name):
    if isinstance(value, bool) or not isinstance(value, (int,float)) or not math.isfinite(value):
        raise EventError(f'{name} must be finite')
    return float(value)


@dataclass(frozen=True)
class Observer:
    latitude: float
    longitude: float
    elevation_m: float = 0.0

    def __post_init__(self):
        latitude = finite(self.latitude, 'latitude')
        if abs(latitude) > 90:
            raise EventError('latitude must be in [-90,90]')
        longitude = finite(self.longitude, 'longitude') % 360.0
        height = finite(self.elevation_m, 'elevation_m')
        if not -1000 <= height <= 100000:
            raise EventError('elevation_m must be in [-1000,100000]')
        object.__setattr__(self, 'longitude', longitude)


@dataclass(frozen=True)
class EventOptions:
    disc: str = 'upper_limb'
    refraction: str = 'bennett'
    pressure_hpa: float = 1010.0
    temperature_c: float = 10.0
    pressure_model: str = 'fixed'
    horizon_degrees: float = 0.0
    horizon_dip: bool = False
    constant_refraction_degrees: float = 34.0/60.0
    earth_radius_m: float = 6378137.0
    earth_flattening: float = 1.0/298.257223563
    rotation_radians_per_second: float = 7.292115e-5
    dip_radius_m: float = 6378137.0
    sun_radius_km: float = 695700.0
    moon_radius_km: float = 1737.4
    scan_step_seconds: float = 3600.0
    derivative_step_seconds: float = 10.0
    time_tolerance_seconds: float = 1e-6
    grazing_tolerance_degrees: float = 1e-9
    search_strategy: str = 'automatic'

    def __post_init__(self):
        for name, choices in (('disc',('upper_limb','center')), ('refraction',('none','bennett','constant')),
                              ('pressure_model',('fixed','standard_atmosphere')), ('search_strategy',('automatic','scan'))):
            if getattr(self,name) not in choices:
                raise EventError(f'unsupported {name}')
        if not isinstance(self.horizon_dip,bool):
            raise EventError('horizon_dip must be boolean')
        for name in self.__dataclass_fields__:
            if name not in ('disc','refraction','pressure_model','horizon_dip','search_strategy'):
                finite(getattr(self,name),name)
        if not 0 <= self.pressure_hpa <= 2000 or not -100 <= self.temperature_c <= 100:
            raise EventError('pressure must be 0..2000 hPa and temperature -100..100 C')
        if not -30 <= self.horizon_degrees <= 89 or not 0 <= self.constant_refraction_degrees <= 5:
            raise EventError('horizon must be -30..89 degrees; constant refraction 0..5 degrees')
        if not 1e6 <= self.earth_radius_m <= 1e7 or not 0 <= self.earth_flattening < 0.1 or self.dip_radius_m <= 0:
            raise EventError('invalid observer ellipsoid or dip radius')
        if self.rotation_radians_per_second < 0 or min(self.sun_radius_km,self.moon_radius_km) <= 0:
            raise EventError('invalid rotation or body radius')
        if not 60 <= self.scan_step_seconds <= 3600 or not 0.1 <= self.derivative_step_seconds <= 30:
            raise EventError('scan step must be 60..3600 s; derivative step 0.1..30 s')
        if not 1e-8 <= self.time_tolerance_seconds <= 0.01 or not 0 <= self.grazing_tolerance_degrees <= 1e-4:
            raise EventError('invalid search time or grazing tolerance')


@dataclass(frozen=True)
class EventResult:
    status: str
    time: Instant | None = None
    reason: str | None = None

    def __post_init__(self):
        if self.status == 'event':
            valid = isinstance(self.time,Instant) and self.reason is None
        elif self.status == 'no_event':
            valid = self.time is None and self.reason in ('opposite_event_only','tangency')
        else:
            valid = self.status in ('always_above','always_below') and self.time is None and self.reason is None
        if not valid:
            raise EventError('event result requires a valid status with exactly its time or reason')


@dataclass(frozen=True)
class RiseSetDay:
    start: Instant
    rise: EventResult
    set: EventResult


def horizon_threshold(observer, options):
    altitude = options.horizon_degrees
    if options.horizon_dip:
        altitude -= math.acos(options.dip_radius_m/(options.dip_radius_m+max(observer.elevation_m,0.0)))*(180.0/math.pi)
    pressure = options.pressure_hpa
    if options.pressure_model == 'standard_atmosphere':
        if observer.elevation_m > 11000:
            raise EventError('standard_atmosphere pressure model is limited to 11000 m')
        pressure = 1013.25*(1.0-(0.0065/288.15)*observer.elevation_m)**5.25588
    if options.refraction == 'none':
        correction = 0.0
    elif options.refraction == 'constant':
        correction = options.constant_refraction_degrees
    else:
        a = min(89.0,max(-1.0,altitude))
        correction = max(0.0,(pressure/1010.0)*(283.0/(273.0+options.temperature_c)) /
                         (60.0*math.tan((a+7.31/(a+4.4))*(math.pi/180.0))))
    return altitude-correction


@dataclass(frozen=True)
class EventGeometry:
    observer: Observer
    options: EventOptions
    sine: float
    cosine: float
    horizontal: float
    vertical: float
    threshold: float

    @classmethod
    def prepare(cls,observer,options):
        phi = observer.latitude*(math.pi/180.0)
        sp,cp = math.sin(phi),math.cos(phi)
        flattening = options.earth_flattening
        n = options.earth_radius_m/math.sqrt(1.0-flattening*(2.0-flattening)*sp*sp)
        return cls(observer,options,sp,cp,(n+observer.elevation_m)*cp/1000.0,
                   (n*(1.0-flattening)**2+observer.elevation_m)*sp/1000.0,
                   horizon_threshold(observer,options))


def event_altitude(ephemeris, body, instant, observer, options=None):
    """Return center altitude, limb semidiameter and event clearance, in degrees."""
    options = EventOptions() if options is None else options
    if not isinstance(observer,Observer) or not isinstance(options,EventOptions) or not isinstance(instant,Instant):
        raise EventError('event altitude requires Observer, EventOptions and Instant values')
    if body not in ('sun','moon'):
        raise EventError('rise/set supports sun and moon')
    return prepared_altitude(ephemeris,body,instant,EventGeometry.prepare(observer,options))


def prepared_altitude(ephemeris,body,instant,geometry):
    return prepared_sample(ephemeris,body,instant,geometry)[0]


def prepared_sample(ephemeris,body,instant,geometry):
    import erfa
    ephemeris.coverage.require(instant)
    observer,options = geometry.observer,geometry.options
    sp,cp = geometry.sine,geometry.cosine
    matrix = orientation(instant,True,False)
    gast = float(erfa.gst06(*instant.ut.parts,*instant.tt.parts,matrix))
    hours = (gast*(12.0/math.pi)+observer.longitude/15.0) % 24.0
    theta = hours*15.0*(math.pi/180.0)
    st,ct = math.sin(theta),math.cos(theta)
    site = (geometry.horizontal*ct,geometry.horizontal*st,geometry.vertical)
    omega = options.rotation_radians_per_second
    velocity = (-omega*site[1],omega*site[0],0.0)
    inverse = transpose(matrix)
    offset = StateVector(multiply(inverse,site),multiply(inverse,velocity))
    position_options = PositionOptions(frame='equatorial')
    context = sample_context(ephemeris,(body,),instant,position_options,Sidereal(Ayanamsa('tropical')),offset,matrix)
    ra,dec,distance = direction(ephemeris,body,context,position_options)
    hour,declination = (theta-ra*(math.pi/180.0)),dec*(math.pi/180.0)
    sd,cd,sh,ch = math.sin(declination),math.cos(declination),math.sin(hour),math.cos(hour)
    up = sp*sd + cp*cd*ch
    east, north = -cd*sh, cp*sd-sp*cd*ch
    altitude = math.atan2(up,math.sqrt(east*east+north*north))*(180.0/math.pi)
    radius = options.sun_radius_km if body == 'sun' else options.moon_radius_km
    ratio = radius/(distance*AU_KM)
    if not 0 <= ratio < 1:
        raise EventError('body radius must be smaller than observer distance')
    limb = math.asin(ratio)*(180.0/math.pi) if options.disc == 'upper_limb' else 0.0
    denominator=math.sqrt(east*east+north*north)
    slope = 0 if denominator == 0 else -cp*cd*sh/denominator*(360.0/86400.0)
    return (altitude,limb,altitude+limb-geometry.threshold),hour,declination,slope


def bisect(function, low, high, tolerance):
    left = function(low)
    for _ in range(80):
        middle = (low+high)/2.0
        value = function(middle)
        if high-low <= tolerance:
            return middle
        if left*value <= 0:
            high = middle
        else:
            low,left = middle,value
    raise EventError('root refinement did not converge')


def bracket_root(function, low, high, tolerance):
    """Safeguarded weighted secant steps; only a verified narrow bracket terminates."""
    left,right = function(low),function(high)
    weighted_left,weighted_right = left,right
    previous = math.inf
    side = 0
    for iteration in range(100):
        if high-low <= tolerance:
            return (low+high)/2.0
        candidate = low + (high-low)*(-weighted_left)/(weighted_right-weighted_left)
        if not low < candidate < high or iteration % 8 == 7:
            candidate = (low+high)/2.0
        value = function(candidate)
        if value == 0:
            return candidate
        if abs(candidate-previous) <= 4*tolerance:
            a,b = max(low,candidate-tolerance/2),min(high,candidate+tolerance/2)
            if function(a)*function(b) <= 0:
                return (a+b)/2.0
        previous = candidate
        if left*value <= 0:
            high,right,weighted_right = candidate,value,value
            weighted_left = weighted_left*0.5 if side == 1 else left
            side = 1
        else:
            low,left,weighted_left = candidate,value,value
            weighted_right = weighted_right*0.5 if side == -1 else right
            side = -1
    raise EventError('root refinement did not converge')


def solar_crossings(ephemeris,after,geometry,model,seeds=None):
    options = geometry.options
    if (options.search_strategy != 'automatic'
            or type(model) not in (ConstantDeltaT,DefaultDeltaT)):
        return None
    standard = EventOptions()
    if any(getattr(options, name) != getattr(standard, name) for name in
           ('earth_radius_m', 'earth_flattening', 'rotation_radians_per_second', 'sun_radius_km')):
        return None
    def sample(seconds):
        return prepared_sample(ephemeris,'sun',Instant(after.ut.adding_seconds(seconds),model),geometry)
    def conditioned(altitude, declination):
        target = geometry.threshold-altitude[1]
        if abs(target) > 2 or abs(declination) > 25*math.pi/180:
            return False
        cosine = (math.sin(target*math.pi/180)-geometry.sine*math.sin(declination))/(geometry.cosine*math.cos(declination))
        return math.isfinite(cosine) and abs(cosine) < 0.9
    if seeds is not None:
        guesses = seeds
    else:
        altitude,hour,declination,_ = sample(43200)
        target = geometry.threshold-altitude[1]
        if not conditioned(altitude, declination):
            return None
        cosine = (math.sin(target*math.pi/180)-geometry.sine*math.sin(declination))/(geometry.cosine*math.cos(declination))
        if abs(cosine) >= 0.9:
            return None
        angle=math.acos(cosine)
        guesses=[]
        for goal in (-angle,angle):
            difference=math.fmod(goal-hour,2*math.pi)
            if difference > math.pi: difference-=2*math.pi
            if difference < -math.pi: difference+=2*math.pi
            guesses.append(43200+difference*(86400/(2*math.pi)))
    roots=[]
    for index,time in enumerate(guesses):
        converged=False
        previous=None
        for _ in range(8):
            if not math.isfinite(time) or not 600 < time < 85800:
                return None
            altitude,_,declination,slope=sample(time)
            if (not conditioned(altitude, declination)
                    or (slope if index==0 else -slope) <= 0.0005):
                return None
            derivative=slope
            if previous is not None and abs(time-previous[0]) > 0.001:
                secant=(altitude[2]-previous[1])/(time-previous[0])
                if secant*derivative > 0 and abs(secant/derivative-1) < 0.1:
                    derivative=secant
            correction=altitude[2]/derivative
            if abs(correction) <= options.time_tolerance_seconds/8:
                converged=True
                break
            if abs(correction) >= 1800:
                return None
            previous=(time,altitude[2])
            time-=correction
        if not converged:
            return None
        roots.append(time)
    return roots if abs(roots[0]-roots[1]) > 3600 else None


def search_events(ephemeris, body, after, observer, window_days=1.0, options=None, delta_t=None, *, seeds=None, allow_prediction=False):
    """Return ordered rise/set pair for one common search window."""
    options = EventOptions() if options is None else options
    if body not in ('sun','moon') or not isinstance(after,Instant) or not isinstance(observer,Observer) or not isinstance(options,EventOptions):
        raise EventError('event search requires sun/moon, Instant, Observer and EventOptions')
    window = finite(window_days,'window_days')*86400.0
    if not 0 < window <= 366*86400:
        raise EventError('window_days must be positive and at most 366')
    model = delta_t if delta_t is not None else ConstantDeltaT(after.delta_t_seconds)
    def instant(seconds):
        return Instant(after.ut.adding_seconds(seconds),model)
    step = options.derivative_step_seconds
    ephemeris.coverage.require(instant(-step),instant(window+step))
    geometry = EventGeometry.prepare(observer,options)
    if allow_prediction and body == 'sun' and window_days == 1:
        roots=solar_crossings(ephemeris,after,geometry,model,seeds)
        if roots is not None:
            return tuple(EventResult('event',instant(time)) for time in roots)
    samples = {}
    def value(seconds):
        if seconds not in samples:
            samples[seconds] = prepared_altitude(ephemeris,body,instant(seconds),geometry)[2]
        return samples[seconds]
    def slope(seconds):
        return (value(seconds+step)-value(seconds-step))/(2.0*step)
    divisions = max(1,math.ceil(window/options.scan_step_seconds))
    grid = [window*i/divisions for i in range(divisions+1)]
    extrema = []
    left, prior = grid[0],slope(grid[0])
    for right in grid[1:]:
        current = slope(right)
        if prior*current < 0:
            extrema.append(bracket_root(slope,left,right,options.time_tolerance_seconds))
        elif current == 0:
            extrema.append(right)
        left,prior = right,current
    points = sorted(set([0.0,window,*extrema]))
    values = [value(t) for t in points]
    tolerance = options.grazing_tolerance_degrees
    if abs(values[0]) <= max(tolerance,abs(slope(0.0))*options.time_tolerance_seconds):
        values[0] = 0.0
    end_tolerance = max(tolerance,abs(slope(window))*options.time_tolerance_seconds)
    tangency = any(0 < t <= window and abs(v) <= tolerance for t,v in zip(points[1:-1],values[1:-1]))
    crossings = []
    for left,right,a,b in zip(points,points[1:],values,values[1:]):
        if a*b < 0 and abs(a) > tolerance and abs(b) > tolerance:
            root = bracket_root(value,left,right,options.time_tolerance_seconds)
            crossings.append(('rise' if b > a else 'set',root))
        elif right == window and abs(b) <= end_tolerance:
            derivative = slope(right)
            if abs(derivative) <= tolerance:
                tangency = True
            elif abs(a) > tolerance:
                crossings.append(('rise' if derivative > 0 else 'set',right))
    crossings = [(kind,t) for kind,t in crossings if t > options.time_tolerance_seconds]
    results = []
    classified = list(values)
    if abs(classified[0]) <= tolerance and not tangency and len(points) > 1:
        classified[0] = value(points[1]/2.0)
    for kind in ('rise','set'):
        matches = [t for event,t in crossings if event == kind and t > options.time_tolerance_seconds]
        if matches:
            results.append(EventResult('event',instant(min(matches))))
        elif tangency:
            results.append(EventResult('no_event',reason='tangency'))
        elif crossings:
            results.append(EventResult('no_event',reason='opposite_event_only'))
        elif min(classified) > tolerance:
            results.append(EventResult('always_above'))
        elif max(classified) < -tolerance:
            results.append(EventResult('always_below'))
        else:
            results.append(EventResult('no_event',reason='tangency'))
    return tuple(results)


def rise_set_series(ephemeris, body, start, days, observer, options=None, delta_t=None):
    if isinstance(days,bool) or not isinstance(days,int) or not 0 <= days <= 366:
        raise EventError('days must be an integer from 0 to 366')
    options = EventOptions() if options is None else options
    if body not in ('sun','moon') or not isinstance(observer,Observer) or not isinstance(options,EventOptions):
        raise EventError('event series requires sun/moon, Observer and EventOptions')
    model = delta_t if delta_t is not None else DefaultDeltaT()
    beginning = start.ut if isinstance(start,Instant) else start
    if not hasattr(beginning,'adding_seconds'):
        from .calendar import JulianDate
        beginning = JulianDate.from_value(beginning)
    results = []
    history=[]
    for day in range(days):
        instant = Instant(beginning.adding_seconds(day*86400.0),model)
        weights={1:(1,),2:(2,-1),3:(3,-3,1),4:(4,-6,4,-1),5:(5,-10,10,-5,1),6:(6,-15,20,-15,6,-1)}.get(len(history),())
        seeds=None if not history else [sum(weight*prior[index] for weight,prior in zip(weights,reversed(history))) for index in range(2)]
        rise,setting = search_events(ephemeris,body,instant,observer,options=options,delta_t=model,seeds=seeds,allow_prediction=True)
        if rise.time is not None and setting.time is not None:
            history.append([(r.time.ut.day_number-instant.ut.day_number)*86400+(r.time.ut.hour-instant.ut.hour)*3600 for r in (rise,setting)])
            history=history[-6:]
        else:
            history=[]
        results.append(RiseSetDay(instant,rise,setting))
    return results
