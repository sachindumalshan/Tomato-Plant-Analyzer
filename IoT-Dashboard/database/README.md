# Dashboard database

This folder contains the local MongoDB service configuration and demo-data
seed script. The backend can use either this local database or MongoDB Atlas.

## Use MongoDB Atlas

1. In Atlas, create a database user with `readWrite` access to
   `tomato_analyzer`.
2. Under **Security → Network Access**, allow the public egress IP of the
   machine running the backend. Do not use `0.0.0.0/0` for a normal setup.
3. Open **Connect → Drivers**, select Node.js, and copy the connection URI.
4. Copy `analyzer-web-dashboard-server/.env.example` to
   `analyzer-web-dashboard-server/.env`.
5. Set `MONGODB_URI` in `.env` to the Atlas URI, keeping
   `/tomato_analyzer` as the database name. If the password contains reserved
   URL characters, percent-encode it.
6. Restart the backend:

   ```sh
   cd IoT-Dashboard/analyzer-web-dashboard-server
   npm start
   ```

The `.env` file is ignored by Git. Never put the Atlas URI in React frontend
code, commit it, or share it in chat or screenshots. The Atlas connection is
made by the backend, so the browser continues using `http://localhost:5000`.

The backend currently exposes read-only dashboard routes. Raspberry Pi data
uploads need authenticated write endpoints; do not put Atlas credentials on
the Pi or connect the Pi directly to the cluster for this setup.

## Use local MongoDB instead

When `MONGODB_URI` is unset, the backend uses
`mongodb://127.0.0.1:27017/tomato_analyzer`. Start the local database from
this folder with `docker compose up -d`. Data persists in the
`research-new-mongodb-data` Docker volume.

To populate an empty database with clearly tagged synthetic readings for all
nine plants, run this from the `Research NEW` folder:

```sh
docker exec -i research-new-mongodb mongosh tomato_analyzer --quiet < IoT-Dashboard/database/seed-demo-data.js
```

The seed script refuses to run if any sensor collection already contains
records. It does not create camera images. Avoid running it against a
production Atlas database.
