HTML_MAP_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
    <style>
        html, body, #map { height: 100%; margin: 0; padding: 0; background-color: #081018; }
        .leaflet-container { background: #081018; }
    </style>
</head>
<body>
    <div id="map"></div>
    <script>
        var map = L.map('map').setView([24.971317, 121.241914], 15);
        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
            maxZoom: 19,
            attribution: '© OpenStreetMap'
        }).addTo(map);

        var roverMarker = L.marker([24.971317, 121.241914]).addTo(map);
        roverMarker.bindPopup("<b>UGV Location</b>").openPopup();

        var firstFix = true;

        function updateLocation(lat, lon) {
            if (lat === 0 && lon === 0) return;
            var newLatLng = new L.LatLng(lat, lon);
            roverMarker.setLatLng(newLatLng);
            
            if (firstFix) {
                map.setView(newLatLng, 17);
                firstFix = false;
            } else {
                map.panTo(newLatLng);
            }
        }
    </script>
</body>
</html>
"""