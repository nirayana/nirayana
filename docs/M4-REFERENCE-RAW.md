# M4 supplied numeric validation

## Validation set: reference_jpl

| Function | Unit | Count | Maximum error | 99th percentile | Failures |
| --- | --- | ---: | ---: | ---: | ---: |
| position | deg (latitude) | 96 | 1.3579814411857072e-07 | 1.3579814411857072e-07 | 0 |
| position | deg (longitude) | 96 | 5.5432797125831712e-06 | 5.5432797125831712e-06 | 0 |
| rise | arcsec (altitude) | 50 | 54.319641938330236 | 54.319641938330236 | 24 |
| rise | s | 86 | 7.613602723183277 | 7.613602723183277 | 43 |
| rise | status | 174 | 0 | 0 | 0 |
| set | arcsec (altitude) | 48 | 56.56859007962565 | 56.56859007962565 | 23 |
| set | reason | 2 | 0 | 0 | 0 |
| set | s | 86 | 7.612932146120599 | 7.612932146120599 | 43 |
| set | status | 174 | 0 | 0 | 0 |

Failing vectors:

- `rise-sun-equator-20260320-inherited.ut_jd`: 3.5618792865896864 s, tolerance 2
- `set-sun-equator-20260320-inherited.ut_jd`: 3.5619814974438668 s, tolerance 2
- `rise-moon-equator-20260320-inherited.ut_jd`: 3.7110547272011019 s, tolerance 2
- `set-moon-equator-20260320-inherited.ut_jd`: 3.749821222120886 s, tolerance 2
- `rise-sun-agra-20260320-inherited.ut_jd`: 4.0013099310518552 s, tolerance 2
- `set-sun-agra-20260320-inherited.ut_jd`: 4.0044208074711207 s, tolerance 2
- `rise-moon-agra-20260320-inherited.ut_jd`: 4.1192208438809885 s, tolerance 2
- `set-moon-agra-20260320-inherited.ut_jd`: 4.249315770749007 s, tolerance 2
- `rise-sun-london-20260320-inherited.ut_jd`: 5.7171388671644507 s, tolerance 2
- `set-sun-london-20260320-inherited.ut_jd`: 5.727621301723218 s, tolerance 2
- `rise-moon-london-20260320-inherited.ut_jd`: 5.9275896144125539 s, tolerance 2
- `set-moon-london-20260320-inherited.ut_jd`: 6.3700061900334504 s, tolerance 2
- `rise-sun-sydney-20260320-inherited.ut_jd`: 4.2924121746665378 s, tolerance 2
- `set-sun-sydney-20260320-inherited.ut_jd`: 4.2878423160502166 s, tolerance 2
- `rise-moon-sydney-20260320-inherited.ut_jd`: 4.6784863203370719 s, tolerance 2
- `set-moon-sydney-20260320-inherited.ut_jd`: 4.4457178315653323 s, tolerance 2
- `rise-sun-reykjavik-20260320-inherited.altitude`: 53.459142448872399 arcsec (altitude), tolerance 2
- `set-sun-reykjavik-20260320-inherited.altitude`: 53.363739873727752 arcsec (altitude), tolerance 2
- `rise-moon-reykjavik-20260320-inherited.altitude`: 53.107152746866149 arcsec (altitude), tolerance 2
- `set-moon-reykjavik-20260320-inherited.altitude`: 53.123795365213589 arcsec (altitude), tolerance 2
- `rise-sun-tromso-20260320-inherited.altitude`: 53.468136845657369 arcsec (altitude), tolerance 2
- `set-sun-tromso-20260320-inherited.altitude`: 53.446471763729697 arcsec (altitude), tolerance 2
- `rise-sun-alert-20260320-inherited.altitude`: 53.45892301324993 arcsec (altitude), tolerance 2
- `set-sun-alert-20260320-inherited.altitude`: 53.450075573294463 arcsec (altitude), tolerance 2
- `rise-sun-vostok-20260320-inherited.altitude`: 53.448807306075622 arcsec (altitude), tolerance 2
- `set-sun-vostok-20260320-inherited.altitude`: 53.462589362606437 arcsec (altitude), tolerance 2
- `rise-moon-vostok-20260320-inherited.altitude`: 53.089163249890483 arcsec (altitude), tolerance 2
- `set-moon-vostok-20260320-inherited.altitude`: 53.097916055368088 arcsec (altitude), tolerance 2
- `rise-sun-equator-20260621-inherited.ut_jd`: 3.8826924919860062 s, tolerance 2
- `set-sun-equator-20260621-inherited.ut_jd`: 3.8824669890288988 s, tolerance 2
- `rise-moon-equator-20260621-inherited.ut_jd`: 3.6480442489548182 s, tolerance 2
- `set-moon-equator-20260621-inherited.ut_jd`: 3.6475280754061146 s, tolerance 2
- `rise-moon-agra-20260621-inherited.ut_jd`: 4.140391386136244 s, tolerance 2
- `set-moon-agra-20260621-inherited.ut_jd`: 4.0629843410584954 s, tolerance 2
- `rise-sun-london-20260621-inherited.ut_jd`: 7.5696597350390249 s, tolerance 2
- `set-sun-london-20260621-inherited.ut_jd`: 7.6002574390159339 s, tolerance 2
- `rise-sun-sydney-20260621-inherited.ut_jd`: 4.860361932533408 s, tolerance 2
- `set-sun-sydney-20260621-inherited.ut_jd`: 4.8590215045631879 s, tolerance 2
- `rise-moon-sydney-20260621-inherited.ut_jd`: 4.3499468287866883 s, tolerance 2
- `set-moon-sydney-20260621-inherited.ut_jd`: 4.4373338795111295 s, tolerance 2
- `rise-moon-reykjavik-20260621-inherited.altitude`: 53.056103077531169 arcsec (altitude), tolerance 2
- `set-moon-reykjavik-20260621-inherited.altitude`: 53.125132541221106 arcsec (altitude), tolerance 2
- `rise-moon-tromso-20260621-inherited.altitude`: 53.072392790557643 arcsec (altitude), tolerance 2
- `set-moon-tromso-20260621-inherited.altitude`: 53.124499284854963 arcsec (altitude), tolerance 2
- `rise-moon-alert-20260621-inherited.altitude`: 53.088697010887472 arcsec (altitude), tolerance 2
- `set-moon-alert-20260621-inherited.altitude`: 53.103710305800348 arcsec (altitude), tolerance 2
- `rise-moon-vostok-20260621-inherited.altitude`: 53.102244179947618 arcsec (altitude), tolerance 2
- `set-moon-vostok-20260621-inherited.altitude`: 53.10681669353778 arcsec (altitude), tolerance 2
- `rise-sun-equator-20260922-inherited.ut_jd`: 3.5615793310508792 s, tolerance 2
- `set-sun-equator-20260922-inherited.ut_jd`: 3.5616692341534417 s, tolerance 2
- `rise-moon-equator-20260922-inherited.ut_jd`: 3.868967061779216 s, tolerance 2
- `set-moon-equator-20260922-inherited.ut_jd`: 3.9222547958349452 s, tolerance 2
- `rise-sun-agra-20260922-inherited.ut_jd`: 4.0044798124380332 s, tolerance 2
- `set-sun-agra-20260922-inherited.ut_jd`: 4.0013492366398395 s, tolerance 2
- `rise-moon-agra-20260922-inherited.ut_jd`: 4.4162068380508401 s, tolerance 2
- `set-moon-agra-20260922-inherited.ut_jd`: 4.4054024810066039 s, tolerance 2
- `rise-sun-london-20260922-inherited.ut_jd`: 5.7293007247974259 s, tolerance 2
- `set-sun-london-20260922-inherited.ut_jd`: 5.717589853078664 s, tolerance 2
- `rise-moon-london-20260922-inherited.ut_jd`: 6.7293556753824646 s, tolerance 2
- `set-moon-london-20260922-inherited.ut_jd`: 7.4236637195669752 s, tolerance 2
- `rise-sun-sydney-20260922-inherited.ut_jd`: 4.2870192651491834 s, tolerance 2
- `set-sun-sydney-20260922-inherited.ut_jd`: 4.2914123396261772 s, tolerance 2
- `rise-moon-sydney-20260922-inherited.ut_jd`: 4.9294917527456406 s, tolerance 2
- `set-moon-sydney-20260922-inherited.ut_jd`: 4.7149812746340558 s, tolerance 2
- `rise-sun-reykjavik-20260922-inherited.altitude`: 53.38719427817837 arcsec (altitude), tolerance 2
- `set-sun-reykjavik-20260922-inherited.altitude`: 53.456022904977999 arcsec (altitude), tolerance 2
- `rise-sun-tromso-20260922-inherited.altitude`: 53.478529143096765 arcsec (altitude), tolerance 2
- `set-sun-tromso-20260922-inherited.altitude`: 53.438621445236038 arcsec (altitude), tolerance 2
- `rise-sun-alert-20260922-inherited.altitude`: 53.461963027661326 arcsec (altitude), tolerance 2
- `set-sun-alert-20260922-inherited.altitude`: 53.458384546473155 arcsec (altitude), tolerance 2
- `rise-sun-vostok-20260922-inherited.altitude`: 53.454715757568081 arcsec (altitude), tolerance 2
- `set-sun-vostok-20260922-inherited.altitude`: 53.438024688974828 arcsec (altitude), tolerance 2
- `rise-sun-equator-20261221-inherited.ut_jd`: 3.8840784928297012 s, tolerance 2
- `set-sun-equator-20261221-inherited.ut_jd`: 3.883832568192247 s, tolerance 2
- `rise-moon-equator-20261221-inherited.ut_jd`: 4.0529336672676664 s, tolerance 2
- `set-moon-equator-20261221-inherited.ut_jd`: 3.9736534558446834 s, tolerance 2
- `rise-sun-agra-20261221-inherited.ut_jd`: 4.4601603661591938 s, tolerance 2
- `set-sun-agra-20261221-inherited.ut_jd`: 4.4587444732634651 s, tolerance 2
- `rise-moon-agra-20261221-inherited.ut_jd`: 4.585966092576399 s, tolerance 2
- `set-moon-agra-20261221-inherited.ut_jd`: 4.716439611368628 s, tolerance 2
- `rise-sun-london-20261221-inherited.ut_jd`: 7.3055157080837319 s, tolerance 2
- `set-sun-london-20261221-inherited.ut_jd`: 7.3134269753794001 s, tolerance 2
- `rise-moon-london-20261221-inherited.ut_jd`: 7.613602723183277 s, tolerance 2
- `set-moon-london-20261221-inherited.ut_jd`: 7.612932146120599 s, tolerance 2
- `rise-sun-sydney-20261221-inherited.ut_jd`: 4.9161836904247025 s, tolerance 2
- `set-sun-sydney-20261221-inherited.ut_jd`: 4.9203651660256753 s, tolerance 2
- `rise-moon-sydney-20261221-inherited.ut_jd`: 5.0705562485756417 s, tolerance 2
- `set-moon-sydney-20261221-inherited.ut_jd`: 5.0747124022976209 s, tolerance 2
- `rise-sun-reykjavik-20261221-inherited.altitude`: 54.319641938330236 arcsec (altitude), tolerance 2
- `set-sun-reykjavik-20261221-inherited.altitude`: 56.56859007962565 arcsec (altitude), tolerance 2
- `rise-moon-reykjavik-20261221-inherited.altitude`: 53.088520190937594 arcsec (altitude), tolerance 2
- `set-moon-reykjavik-20261221-inherited.altitude`: 53.110398393177462 arcsec (altitude), tolerance 2
- `rise-sun-equator-19881129-inherited.ut_jd`: 3.8304176396799505 s, tolerance 2
- `set-sun-equator-19881129-inherited.ut_jd`: 3.8323315834546179 s, tolerance 2
- `rise-sun-agra-19881129-inherited.ut_jd`: 4.380570681985585 s, tolerance 2
- `set-sun-agra-19881129-inherited.ut_jd`: 4.3801553676466654 s, tolerance 2
- `rise-moon-agra-19881129-inherited.ut_jd`: 4.3523866700908798 s, tolerance 2
- `set-moon-agra-19881129-inherited.ut_jd`: 4.3529877095426883 s, tolerance 2
- `rise-sun-london-19881129-inherited.ut_jd`: 6.9851888005278084 s, tolerance 2
- `set-sun-london-19881129-inherited.ut_jd`: 6.9844996672941306 s, tolerance 2
- `rise-moon-london-19881129-inherited.ut_jd`: 6.5858130630260803 s, tolerance 2
- `set-moon-london-19881129-inherited.ut_jd`: 6.5194379023111537 s, tolerance 2
- `rise-sun-sydney-19881129-inherited.ut_jd`: 4.8099894877580596 s, tolerance 2
- `set-sun-sydney-19881129-inherited.ut_jd`: 4.8123273387908228 s, tolerance 2
- `rise-moon-sydney-19881129-inherited.ut_jd`: 4.6450775108262121 s, tolerance 2
- `set-moon-sydney-19881129-inherited.ut_jd`: 4.6581618738400721 s, tolerance 2
- `rise-sun-reykjavik-19881129-inherited.altitude`: 53.711159143027309 arcsec (altitude), tolerance 2
- `set-sun-reykjavik-19881129-inherited.altitude`: 54.069003762286187 arcsec (altitude), tolerance 2
- `rise-moon-tromso-19881129-inherited.altitude`: 53.099685866317081 arcsec (altitude), tolerance 2
- `set-moon-tromso-19881129-inherited.altitude`: 53.102277748552318 arcsec (altitude), tolerance 2
- `rise-moon-vostok-19881129-inherited.altitude`: 53.101612086818584 arcsec (altitude), tolerance 2
- `rise-sun-equator-20500505-inherited.ut_jd`: 3.5841842431722171 s, tolerance 2
- `set-sun-equator-20500505-inherited.ut_jd`: 3.8414408276423728 s, tolerance 2
- `rise-moon-equator-20500505-inherited.ut_jd`: 3.6331051516995672 s, tolerance 2
- `set-moon-equator-20500505-inherited.ut_jd`: 3.8621981914317871 s, tolerance 2
- `rise-sun-london-20500505-inherited.ut_jd`: 6.3416147866611539 s, tolerance 2
- `set-sun-london-20500505-inherited.ut_jd`: 6.6291086608785577 s, tolerance 2
- `rise-moon-london-20500505-inherited.ut_jd`: 6.3316613167089031 s, tolerance 2
- `set-moon-london-20500505-inherited.ut_jd`: 6.2420552945178898 s, tolerance 2
- `rise-sun-sydney-20500505-inherited.ut_jd`: 4.4239788600847874 s, tolerance 2
- `set-sun-sydney-20500505-inherited.ut_jd`: 4.667809061640682 s, tolerance 2
- `rise-moon-sydney-20500505-inherited.ut_jd`: 4.3790854605333607 s, tolerance 2
- `set-moon-sydney-20500505-inherited.ut_jd`: 4.7544278111033123 s, tolerance 2
- `rise-sun-reykjavik-20500505-inherited.altitude`: 52.595546659746702 arcsec (altitude), tolerance 2
- `set-sun-reykjavik-20500505-inherited.altitude`: 53.764869886297895 arcsec (altitude), tolerance 2
- `rise-moon-reykjavik-20500505-inherited.altitude`: 52.437297042229417 arcsec (altitude), tolerance 2
- `set-moon-reykjavik-20500505-inherited.altitude`: 53.835576774727741 arcsec (altitude), tolerance 2
- `rise-sun-tromso-20500505-inherited.altitude`: 53.110558568240677 arcsec (altitude), tolerance 2
- `set-sun-tromso-20500505-inherited.altitude`: 53.813746245126516 arcsec (altitude), tolerance 2
- `rise-moon-tromso-20500505-inherited.altitude`: 52.597783665098461 arcsec (altitude), tolerance 2
- `set-moon-tromso-20500505-inherited.altitude`: 53.672621752002584 arcsec (altitude), tolerance 2
- `rise-moon-vostok-20500505-inherited.altitude`: 53.058383815598376 arcsec (altitude), tolerance 2
- `set-moon-vostok-20500505-inherited.altitude`: 53.18241611481249 arcsec (altitude), tolerance 2

### Events moon, abs(latitude)<60: reference_jpl

| Function | Unit | Count | Maximum error | 99th percentile | Failures |
| --- | --- | ---: | ---: | ---: | ---: |
| rise | s | 42 | 7.613602723183277 | 7.613602723183277 | 21 |
| rise | status | 42 | 0 | 0 | 0 |
| set | s | 42 | 7.612932146120599 | 7.612932146120599 | 21 |
| set | status | 42 | 0 | 0 | 0 |

Failing vectors:

- `rise-moon-equator-20260320-inherited.ut_jd`: 3.7110547272011019 s, tolerance 2
- `set-moon-equator-20260320-inherited.ut_jd`: 3.749821222120886 s, tolerance 2
- `rise-moon-agra-20260320-inherited.ut_jd`: 4.1192208438809885 s, tolerance 2
- `set-moon-agra-20260320-inherited.ut_jd`: 4.249315770749007 s, tolerance 2
- `rise-moon-london-20260320-inherited.ut_jd`: 5.9275896144125539 s, tolerance 2
- `set-moon-london-20260320-inherited.ut_jd`: 6.3700061900334504 s, tolerance 2
- `rise-moon-sydney-20260320-inherited.ut_jd`: 4.6784863203370719 s, tolerance 2
- `set-moon-sydney-20260320-inherited.ut_jd`: 4.4457178315653323 s, tolerance 2
- `rise-moon-equator-20260621-inherited.ut_jd`: 3.6480442489548182 s, tolerance 2
- `set-moon-equator-20260621-inherited.ut_jd`: 3.6475280754061146 s, tolerance 2
- `rise-moon-agra-20260621-inherited.ut_jd`: 4.140391386136244 s, tolerance 2
- `set-moon-agra-20260621-inherited.ut_jd`: 4.0629843410584954 s, tolerance 2
- `rise-moon-sydney-20260621-inherited.ut_jd`: 4.3499468287866883 s, tolerance 2
- `set-moon-sydney-20260621-inherited.ut_jd`: 4.4373338795111295 s, tolerance 2
- `rise-moon-equator-20260922-inherited.ut_jd`: 3.868967061779216 s, tolerance 2
- `set-moon-equator-20260922-inherited.ut_jd`: 3.9222547958349452 s, tolerance 2
- `rise-moon-agra-20260922-inherited.ut_jd`: 4.4162068380508401 s, tolerance 2
- `set-moon-agra-20260922-inherited.ut_jd`: 4.4054024810066039 s, tolerance 2
- `rise-moon-london-20260922-inherited.ut_jd`: 6.7293556753824646 s, tolerance 2
- `set-moon-london-20260922-inherited.ut_jd`: 7.4236637195669752 s, tolerance 2
- `rise-moon-sydney-20260922-inherited.ut_jd`: 4.9294917527456406 s, tolerance 2
- `set-moon-sydney-20260922-inherited.ut_jd`: 4.7149812746340558 s, tolerance 2
- `rise-moon-equator-20261221-inherited.ut_jd`: 4.0529336672676664 s, tolerance 2
- `set-moon-equator-20261221-inherited.ut_jd`: 3.9736534558446834 s, tolerance 2
- `rise-moon-agra-20261221-inherited.ut_jd`: 4.585966092576399 s, tolerance 2
- `set-moon-agra-20261221-inherited.ut_jd`: 4.716439611368628 s, tolerance 2
- `rise-moon-london-20261221-inherited.ut_jd`: 7.613602723183277 s, tolerance 2
- `set-moon-london-20261221-inherited.ut_jd`: 7.612932146120599 s, tolerance 2
- `rise-moon-sydney-20261221-inherited.ut_jd`: 5.0705562485756417 s, tolerance 2
- `set-moon-sydney-20261221-inherited.ut_jd`: 5.0747124022976209 s, tolerance 2
- `rise-moon-agra-19881129-inherited.ut_jd`: 4.3523866700908798 s, tolerance 2
- `set-moon-agra-19881129-inherited.ut_jd`: 4.3529877095426883 s, tolerance 2
- `rise-moon-london-19881129-inherited.ut_jd`: 6.5858130630260803 s, tolerance 2
- `set-moon-london-19881129-inherited.ut_jd`: 6.5194379023111537 s, tolerance 2
- `rise-moon-sydney-19881129-inherited.ut_jd`: 4.6450775108262121 s, tolerance 2
- `set-moon-sydney-19881129-inherited.ut_jd`: 4.6581618738400721 s, tolerance 2
- `rise-moon-equator-20500505-inherited.ut_jd`: 3.6331051516995672 s, tolerance 2
- `set-moon-equator-20500505-inherited.ut_jd`: 3.8621981914317871 s, tolerance 2
- `rise-moon-london-20500505-inherited.ut_jd`: 6.3316613167089031 s, tolerance 2
- `set-moon-london-20500505-inherited.ut_jd`: 6.2420552945178898 s, tolerance 2
- `rise-moon-sydney-20500505-inherited.ut_jd`: 4.3790854605333607 s, tolerance 2
- `set-moon-sydney-20500505-inherited.ut_jd`: 4.7544278111033123 s, tolerance 2

### Events moon, abs(latitude)>=60: reference_jpl

| Function | Unit | Count | Maximum error | 99th percentile | Failures |
| --- | --- | ---: | ---: | ---: | ---: |
| rise | arcsec (altitude) | 25 | 53.107152746866149 | 53.107152746866149 | 12 |
| rise | status | 41 | 0 | 0 | 0 |
| set | arcsec (altitude) | 23 | 53.835576774727741 | 53.835576774727741 | 11 |
| set | reason | 2 | 0 | 0 | 0 |
| set | status | 41 | 0 | 0 | 0 |

Failing vectors:

- `rise-moon-reykjavik-20260320-inherited.altitude`: 53.107152746866149 arcsec (altitude), tolerance 2
- `set-moon-reykjavik-20260320-inherited.altitude`: 53.123795365213589 arcsec (altitude), tolerance 2
- `rise-moon-vostok-20260320-inherited.altitude`: 53.089163249890483 arcsec (altitude), tolerance 2
- `set-moon-vostok-20260320-inherited.altitude`: 53.097916055368088 arcsec (altitude), tolerance 2
- `rise-moon-reykjavik-20260621-inherited.altitude`: 53.056103077531169 arcsec (altitude), tolerance 2
- `set-moon-reykjavik-20260621-inherited.altitude`: 53.125132541221106 arcsec (altitude), tolerance 2
- `rise-moon-tromso-20260621-inherited.altitude`: 53.072392790557643 arcsec (altitude), tolerance 2
- `set-moon-tromso-20260621-inherited.altitude`: 53.124499284854963 arcsec (altitude), tolerance 2
- `rise-moon-alert-20260621-inherited.altitude`: 53.088697010887472 arcsec (altitude), tolerance 2
- `set-moon-alert-20260621-inherited.altitude`: 53.103710305800348 arcsec (altitude), tolerance 2
- `rise-moon-vostok-20260621-inherited.altitude`: 53.102244179947618 arcsec (altitude), tolerance 2
- `set-moon-vostok-20260621-inherited.altitude`: 53.10681669353778 arcsec (altitude), tolerance 2
- `rise-moon-reykjavik-20261221-inherited.altitude`: 53.088520190937594 arcsec (altitude), tolerance 2
- `set-moon-reykjavik-20261221-inherited.altitude`: 53.110398393177462 arcsec (altitude), tolerance 2
- `rise-moon-tromso-19881129-inherited.altitude`: 53.099685866317081 arcsec (altitude), tolerance 2
- `set-moon-tromso-19881129-inherited.altitude`: 53.102277748552318 arcsec (altitude), tolerance 2
- `rise-moon-vostok-19881129-inherited.altitude`: 53.101612086818584 arcsec (altitude), tolerance 2
- `rise-moon-reykjavik-20500505-inherited.altitude`: 52.437297042229417 arcsec (altitude), tolerance 2
- `set-moon-reykjavik-20500505-inherited.altitude`: 53.835576774727741 arcsec (altitude), tolerance 2
- `rise-moon-tromso-20500505-inherited.altitude`: 52.597783665098461 arcsec (altitude), tolerance 2
- `set-moon-tromso-20500505-inherited.altitude`: 53.672621752002584 arcsec (altitude), tolerance 2
- `rise-moon-vostok-20500505-inherited.altitude`: 53.058383815598376 arcsec (altitude), tolerance 2
- `set-moon-vostok-20500505-inherited.altitude`: 53.18241611481249 arcsec (altitude), tolerance 2

### Events sun, abs(latitude)<60: reference_jpl

| Function | Unit | Count | Maximum error | 99th percentile | Failures |
| --- | --- | ---: | ---: | ---: | ---: |
| rise | s | 44 | 7.5696597350390249 | 7.5696597350390249 | 22 |
| rise | status | 44 | 0 | 0 | 0 |
| set | s | 44 | 7.6002574390159339 | 7.6002574390159339 | 22 |
| set | status | 44 | 0 | 0 | 0 |

Failing vectors:

- `rise-sun-equator-20260320-inherited.ut_jd`: 3.5618792865896864 s, tolerance 2
- `set-sun-equator-20260320-inherited.ut_jd`: 3.5619814974438668 s, tolerance 2
- `rise-sun-agra-20260320-inherited.ut_jd`: 4.0013099310518552 s, tolerance 2
- `set-sun-agra-20260320-inherited.ut_jd`: 4.0044208074711207 s, tolerance 2
- `rise-sun-london-20260320-inherited.ut_jd`: 5.7171388671644507 s, tolerance 2
- `set-sun-london-20260320-inherited.ut_jd`: 5.727621301723218 s, tolerance 2
- `rise-sun-sydney-20260320-inherited.ut_jd`: 4.2924121746665378 s, tolerance 2
- `set-sun-sydney-20260320-inherited.ut_jd`: 4.2878423160502166 s, tolerance 2
- `rise-sun-equator-20260621-inherited.ut_jd`: 3.8826924919860062 s, tolerance 2
- `set-sun-equator-20260621-inherited.ut_jd`: 3.8824669890288988 s, tolerance 2
- `rise-sun-london-20260621-inherited.ut_jd`: 7.5696597350390249 s, tolerance 2
- `set-sun-london-20260621-inherited.ut_jd`: 7.6002574390159339 s, tolerance 2
- `rise-sun-sydney-20260621-inherited.ut_jd`: 4.860361932533408 s, tolerance 2
- `set-sun-sydney-20260621-inherited.ut_jd`: 4.8590215045631879 s, tolerance 2
- `rise-sun-equator-20260922-inherited.ut_jd`: 3.5615793310508792 s, tolerance 2
- `set-sun-equator-20260922-inherited.ut_jd`: 3.5616692341534417 s, tolerance 2
- `rise-sun-agra-20260922-inherited.ut_jd`: 4.0044798124380332 s, tolerance 2
- `set-sun-agra-20260922-inherited.ut_jd`: 4.0013492366398395 s, tolerance 2
- `rise-sun-london-20260922-inherited.ut_jd`: 5.7293007247974259 s, tolerance 2
- `set-sun-london-20260922-inherited.ut_jd`: 5.717589853078664 s, tolerance 2
- `rise-sun-sydney-20260922-inherited.ut_jd`: 4.2870192651491834 s, tolerance 2
- `set-sun-sydney-20260922-inherited.ut_jd`: 4.2914123396261772 s, tolerance 2
- `rise-sun-equator-20261221-inherited.ut_jd`: 3.8840784928297012 s, tolerance 2
- `set-sun-equator-20261221-inherited.ut_jd`: 3.883832568192247 s, tolerance 2
- `rise-sun-agra-20261221-inherited.ut_jd`: 4.4601603661591938 s, tolerance 2
- `set-sun-agra-20261221-inherited.ut_jd`: 4.4587444732634651 s, tolerance 2
- `rise-sun-london-20261221-inherited.ut_jd`: 7.3055157080837319 s, tolerance 2
- `set-sun-london-20261221-inherited.ut_jd`: 7.3134269753794001 s, tolerance 2
- `rise-sun-sydney-20261221-inherited.ut_jd`: 4.9161836904247025 s, tolerance 2
- `set-sun-sydney-20261221-inherited.ut_jd`: 4.9203651660256753 s, tolerance 2
- `rise-sun-equator-19881129-inherited.ut_jd`: 3.8304176396799505 s, tolerance 2
- `set-sun-equator-19881129-inherited.ut_jd`: 3.8323315834546179 s, tolerance 2
- `rise-sun-agra-19881129-inherited.ut_jd`: 4.380570681985585 s, tolerance 2
- `set-sun-agra-19881129-inherited.ut_jd`: 4.3801553676466654 s, tolerance 2
- `rise-sun-london-19881129-inherited.ut_jd`: 6.9851888005278084 s, tolerance 2
- `set-sun-london-19881129-inherited.ut_jd`: 6.9844996672941306 s, tolerance 2
- `rise-sun-sydney-19881129-inherited.ut_jd`: 4.8099894877580596 s, tolerance 2
- `set-sun-sydney-19881129-inherited.ut_jd`: 4.8123273387908228 s, tolerance 2
- `rise-sun-equator-20500505-inherited.ut_jd`: 3.5841842431722171 s, tolerance 2
- `set-sun-equator-20500505-inherited.ut_jd`: 3.8414408276423728 s, tolerance 2
- `rise-sun-london-20500505-inherited.ut_jd`: 6.3416147866611539 s, tolerance 2
- `set-sun-london-20500505-inherited.ut_jd`: 6.6291086608785577 s, tolerance 2
- `rise-sun-sydney-20500505-inherited.ut_jd`: 4.4239788600847874 s, tolerance 2
- `set-sun-sydney-20500505-inherited.ut_jd`: 4.667809061640682 s, tolerance 2

### Events sun, abs(latitude)>=60: reference_jpl

| Function | Unit | Count | Maximum error | 99th percentile | Failures |
| --- | --- | ---: | ---: | ---: | ---: |
| rise | arcsec (altitude) | 25 | 54.319641938330236 | 54.319641938330236 | 12 |
| rise | status | 47 | 0 | 0 | 0 |
| set | arcsec (altitude) | 25 | 56.56859007962565 | 56.56859007962565 | 12 |
| set | status | 47 | 0 | 0 | 0 |

Failing vectors:

- `rise-sun-reykjavik-20260320-inherited.altitude`: 53.459142448872399 arcsec (altitude), tolerance 2
- `set-sun-reykjavik-20260320-inherited.altitude`: 53.363739873727752 arcsec (altitude), tolerance 2
- `rise-sun-tromso-20260320-inherited.altitude`: 53.468136845657369 arcsec (altitude), tolerance 2
- `set-sun-tromso-20260320-inherited.altitude`: 53.446471763729697 arcsec (altitude), tolerance 2
- `rise-sun-alert-20260320-inherited.altitude`: 53.45892301324993 arcsec (altitude), tolerance 2
- `set-sun-alert-20260320-inherited.altitude`: 53.450075573294463 arcsec (altitude), tolerance 2
- `rise-sun-vostok-20260320-inherited.altitude`: 53.448807306075622 arcsec (altitude), tolerance 2
- `set-sun-vostok-20260320-inherited.altitude`: 53.462589362606437 arcsec (altitude), tolerance 2
- `rise-sun-reykjavik-20260922-inherited.altitude`: 53.38719427817837 arcsec (altitude), tolerance 2
- `set-sun-reykjavik-20260922-inherited.altitude`: 53.456022904977999 arcsec (altitude), tolerance 2
- `rise-sun-tromso-20260922-inherited.altitude`: 53.478529143096765 arcsec (altitude), tolerance 2
- `set-sun-tromso-20260922-inherited.altitude`: 53.438621445236038 arcsec (altitude), tolerance 2
- `rise-sun-alert-20260922-inherited.altitude`: 53.461963027661326 arcsec (altitude), tolerance 2
- `set-sun-alert-20260922-inherited.altitude`: 53.458384546473155 arcsec (altitude), tolerance 2
- `rise-sun-vostok-20260922-inherited.altitude`: 53.454715757568081 arcsec (altitude), tolerance 2
- `set-sun-vostok-20260922-inherited.altitude`: 53.438024688974828 arcsec (altitude), tolerance 2
- `rise-sun-reykjavik-20261221-inherited.altitude`: 54.319641938330236 arcsec (altitude), tolerance 2
- `set-sun-reykjavik-20261221-inherited.altitude`: 56.56859007962565 arcsec (altitude), tolerance 2
- `rise-sun-reykjavik-19881129-inherited.altitude`: 53.711159143027309 arcsec (altitude), tolerance 2
- `set-sun-reykjavik-19881129-inherited.altitude`: 54.069003762286187 arcsec (altitude), tolerance 2
- `rise-sun-reykjavik-20500505-inherited.altitude`: 52.595546659746702 arcsec (altitude), tolerance 2
- `set-sun-reykjavik-20500505-inherited.altitude`: 53.764869886297895 arcsec (altitude), tolerance 2
- `rise-sun-tromso-20500505-inherited.altitude`: 53.110558568240677 arcsec (altitude), tolerance 2
- `set-sun-tromso-20500505-inherited.altitude`: 53.813746245126516 arcsec (altitude), tolerance 2

Original supplied conventions, including default 2 s / 2 arcsec bounds. Refraction convention failures are intentionally visible.

The 348 event rows contain 270 events (172 below 60 degrees, 98 altitude checks), 40 always-above, 36 always-below, and two opposite-event-only results. Tangency retests described by the maintainer are not in this file.
