# SKY ACE: Horizon

Mobile-first 3D flight game (Three.js + TypeScript), built into the single file `flight.html`
with `node scripts/buildFlight.mjs`. Non-commercial project.

## Credits and licenses

### 3D aircraft models — CC BY-NC-SA 4.0
The scanned fighter airframes are modified versions of free models by **bohmerang** on Sketchfab,
licensed under [Creative Commons Attribution-NonCommercial-ShareAlike 4.0](http://creativecommons.org/licenses/by-nc-sa/4.0/).
Changes: re-packed and quantized geometry, split into animated parts (stabilators, gear doors), national
insignia and unit codes painted out, our own fictional markings and liveries, re-encoded textures.
The modified models (`flight/src/assets/models/*.skm`) remain under CC BY-NC-SA 4.0, and because of the
NonCommercial term this game must not be sold or monetized.

| In game | Source model | Author | Link |
|---|---|---|---|
| Specter SF-7 (스펙터) | F-22 Raptor - Fighter Jet - Free | bohmerang | https://sketchfab.com/3d-models/f-22-raptor-fighter-jet-free-508de5c48845456bb033fb267ebe1d1e |
| Strix F-9 (스트릭스) | F-16 Fighting Falcon - Fighter Jet - Free | bohmerang | https://sketchfab.com/3d-models/f-16-fighting-falcon-fighter-jet-free-f0b00989e5634764848ef2c235c64db5 |
| Hostile fighter | Sukhoi Su-57 Felon - Fighter Jet - Free | bohmerang | https://sketchfab.com/3d-models/sukhoi-su-57-felon-fighter-jet-free-59995d6f34ba4bb7990195be3a745fc5 |
| Hostile fighter | F-15E Strike Eagle - Fighter Jet - Free | bohmerang | https://sketchfab.com/3d-models/f-15e-strike-eagle-fighter-jet-free-fff7d75490474e9b964d90cc031c8d01 |
| Hostile fighter | Dassault Rafale (M) - Fighter Jet - Free | bohmerang | https://sketchfab.com/3d-models/dassault-rafale-m-fighter-jet-free-0abf2465adb04bc8bc638688fa54ce21 |

In-game names, designations and markings are fictional; no manufacturer or national marks are used.

### Map data
- Seoul buildings, roads and water: © OpenStreetMap contributors, ODbL 1.0 (openstreetmap.org/copyright).
- Coastline: Natural Earth 10m land (public domain).
- Elevation: Terrarium terrain tiles (Mapzen / AWS Terrain Tiles; SRTM, GMTED2010, ETOPO1).

### Fonts
- Bebas Neue, Chakra Petch — SIL Open Font License 1.1.

### Code
- three.js (MIT), meshoptimizer decoder (MIT).
