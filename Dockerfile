FROM node:22-alpine

WORKDIR /srv
COPY server.mjs psychologists_enriched_20.json index.html compare_portraits.html /srv/
COPY crm /srv/crm
COPY sites /srv/sites
COPY generated /srv/generated
COPY assets /srv/assets
COPY ref_miatell /srv/ref_miatell

EXPOSE 8080
CMD ["node", "/srv/server.mjs"]
