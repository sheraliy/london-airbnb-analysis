-- Synthetic raw data for CI. Contains NO real Inside Airbnb data.
-- Mirrors the raw layer: all listing columns as text, as in raw.listings.
-- 40 listings: 35 should survive clean_listings
--   ids 31-32: price below 10 (filtered), id 33: price above 1000 (filtered),
--   ids 34-35: missing price (filtered); the other 35 pass.
create schema if not exists raw;

drop table if exists raw.listings;
create table raw.listings (
    id text,
    price text,
    room_type text,
    neighbourhood_cleansed text,
    latitude text,
    longitude text,
    number_of_reviews text,
    review_scores_rating text,
    accommodates text
);

insert into raw.listings
select
    i::text,
    case
        when i in (31, 32) then '$5.00'
        when i = 33 then '$1,500.00'
        when i in (34, 35) then ''
        when i <= 30 then '$' || (50 + i * 10) || '.00'
        else '$100.00'
    end,
    (array['Entire home/apt', 'Private room', 'Shared room', 'Hotel room'])[1 + i % 4],
    (array['Camden', 'Westminster', 'Sutton'])[1 + i % 3],
    (51.45 + i * 0.003)::text,
    (-0.20 + i * 0.003)::text,
    (i * 2)::text,
    (4.0 + (i % 10) / 10.0)::text,
    (1 + i % 4)::text
from generate_series(1, 40) as i;

drop table if exists raw.listing_nearest_station;
create table raw.listing_nearest_station (
    listing_id bigint,
    nearest_station text,
    station_zone text,
    distance_m double precision
);

insert into raw.listing_nearest_station
select
    i,
    'Test Station ' || (i % 5),
    (array['1', '1 2', '2', '3'])[1 + i % 4],
    100 + i * 60
from generate_series(1, 40) as i;
