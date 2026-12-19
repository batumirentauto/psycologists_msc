FROM caddy:2-alpine

COPY Caddyfile /etc/caddy/Caddyfile
COPY index.html compare_portraits.html /srv/
COPY sites /srv/sites
COPY generated /srv/generated
COPY assets /srv/assets
COPY ref_miatell /srv/ref_miatell
