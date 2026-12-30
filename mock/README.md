# Amadeus example replies

These files are the official examples from Amadeus's published API specs
(github.com/amadeus4dev/amadeus-open-api-specification, MIT licence,
Copyright (c) 2017 Amadeus IT Group SA). They are not Jettofly data.

| File | Amadeus API |
| --- | --- |
| flight_offers_search_example.json | Flight Offers Search v2, reply |
| flight_offers_price_example.json | Flight Offers Price v1, reply |
| flight_create_orders_request_example.json | Flight Create Orders v1, request |
| flight_create_orders_example.json | Flight Create Orders v1, reply |

The tests in `tests/` read these files with `offers.py`, so we know the
code understands Amadeus's exact format. The pretend replies the website
uses in mock mode come from `mock_amadeus.py`, which builds replies in the
same format for any route and date.
