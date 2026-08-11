Gather data by acting as a "headless" client for the Sensus Analytics portal. Since Sensus does not provide a public, documented API for residential users, the integration performs web polling (cloud-to-cloud) to extract the JSON data typically used by your web browser when you log into the utility portal.

Breakdown of the data gathering process:

1. Authentication Handshake
The integration uses the aiohttp library to communicate with the portal. It sends a POST request to the login endpoint of your specific city's subdomain (e.g., https://my-cityname.sensus-analytics.com/login.html).

It passes your Username and Password in the request body.

It captures the Session Cookies returned by the server, which are then used to authorize subsequent data requests.

2. Targeting the Internal API
Once authenticated, the integration doesn't "scrape" the HTML of the website (which is fragile). Instead, it targets the XHR/JSON endpoints that the portal uses to populate its charts and tables.

It makes a GET request to endpoints like /api/v1/usage.

It passes specific parameters such as your Account Number and Meter ID to filter the results.

3. Data Transformation
The portal returns a large, complex JSON blob containing historical telemetry. The integration then:

Parses the Odometer: Extracts the total cumulative usage (meter reading).

Calculates Intervals: Looks at the most recent data points to determine "last hour" or "daily" usage.

Applies Local Logic: It uses the "Tier" information you provided during setup (like price per gallon) to calculate estimated billing costs within Home Assistant, as the portal itself often doesn't provide real-time cost increments in the raw data.

4. Periodic Polling
Because Home Assistant needs to stay updated, the integration uses a DataUpdateCoordinator.

It polls the Sensus servers on a set interval (usually once per hour).

It updates all related sensors (Daily Usage, Battery Status, Meter ID, etc.) simultaneously from that single JSON response to minimize the number of times it has to log into the portal.

Summary of the Data Flow

Home Assistant requests an update via the integration.

Integration sends credentials to Sensus Portal.

Sensus Portal returns a JSON Data Blob.

Integration extracts specific values (Gallons, Read Date).

Sensors in Home Assistant update their states.