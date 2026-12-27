# blender-gyantas-nyomtatas

Claude-plugin Blender-modellezéshez és 3D-nyomtatáshoz. Claude ezzel a nyitott Blendert vezérli, figurákat épít referenciaképek alapján, majd előkészíti a modellt **szálas (FDM)** vagy **gyantás (SLA)** nyomtatásra: darabol, illeszt, üregel, támaszt tesz alá és ellenőriz.

A plugin öt skillből áll. Claude magától választja ki közülük, amelyik a feladathoz kell, elég magyarul leírni, mit szeretnél.

## Mire képes?

### 1. Blender vezérlése és figurák építése: `blender-bridge`

- Kapcsolódik a megnyitott Blenderhez: megnézi a jelenetet, Python-kódot futtat, képet készít, exportál.
- A nehéz számításokat külön, háttérben futó Blenderben végzi, így a te ablakod nem fagy le.
- Embereket mindig **anatómiai alaptestből** indít (férfi, női test, fej, kéz, láb, szem, állkapocs, koponya).
- Kezet hajlít természetes pózba, fejet igazít fényképekhez.
- A modellt a referenciaképpel egymás mellé téve ellenőrzi, körbeforgatva és közelről is.
- Átvizsgálja a kész modellt: zárt-e, van-e laza darab, elég vastag-e a fal.

### 2. Kész építőelemek: `model-toolbox`

| Elem | Mit készít |
|---|---|
| Hajfonat | háromágú fonat hajgumival és bojttal, tetszőleges vonal mentén |
| Ruha | testre ejtett köpeny, szoknya, takaró vagy csuklya, nyomtatható vastagsággal |
| Lánc, kötél | lánc, horgonylánc, sodrott kötél, testre simuló láncing |
| Mozgatható ízület | gömb- vagy csapízület, két külön STL-ben |
| Felületminta | valódi bőr, kéreg, kő vagy szövet mintája a modellbe nyomva |
| Izomatlasz | név vagy hely szerint megmutatja az izmokat és csontokat |
| Négyszögháló | rendezett háló további szobrászathoz |

### 3. Nyomtatási mód tisztázása: `print-method`

Tervezés előtt megkérdezi, hogy FDM-re vagy gyantára készül-e a modell, mert ettől függ a falvastagság, a csatlakozás és a vágás helye.

### 4. Gyantás nyomtatás: `resin-print-prep`

- Úgy darabol, hogy a varrat rejtve maradjon (láb a szoknyába, nyak a gallérba), és ellenőrzi az illesztést.
- Üregel, kifolyólyukakat tesz rejtett helyre, és megkeresi a bezárt üregeket.
- Megkeresi a jó dőlésszöget, és sok apró hegyű támaszt épít összefüggő talppal.
- Rétegenként ellenőrzi, hogy nem indul-e valami a levegőben.
- A már szeletelt `.ctb` vagy `.goo` fájlban is megkeresi a levegőben induló részeket, a gyantacsapdákat és a szívó üregeket.

### 5. Szálas nyomtatás: `fdm-print-prep`

- Úgy tervez és darabol, hogy minél kevesebb támasz kelljen.
- Csatlakozókat készít: fekvő csap, fém- vagy filamentrúd, mágnes, csavar, fecskefarok.
- Tájolást keres, rétegenként ellenőriz.
- Bambu Studióval próbaszeletel, és megmondja a támasz mennyiségét, az időt és az anyagot.

## Milyen addonokat és csomagokat használ?

### A repóban benne van

| Csomag | Mire kell | Licenc |
|---|---|---|
| [Human Base Meshes](https://www.blender.org/download/demo-files/) 1.4.1, válogatott részek | emberi alaptestek | CC0 ([részletek](skills/blender-bridge/assets/human/LICENSE.md)) |

A fonat, a lánc, a kötél, a ruha, a támaszépítő, az üregelő, a daraboló és az ellenőrző szkriptek a plugin saját kódjai.

### A telepítő szkript tölti le a hivatalos helyről

A `setup.ps1` rögzített verziókat tölt le, és ellenőrzi az SHA-256-összegüket. A Blenderbe nem telepít semmit, a csomagok a `%USERPROFILE%\blender-eszkozok` mappába kerülnek (kb. 110 MB letöltés, 500 MB hely).

| Csomag | Mire kell | Licenc |
|---|---|---|
| [Plume ALFATORA](https://extensions.blender.org/add-ons/plume-alfatora/) 3.49.0 (Blender-addon) | láncing | GPL-3.0 |
| [Click Joints](https://extensions.blender.org/add-ons/click-joints/) 0.1.14 (Blender-addon) | ízületek | GPL-3.0 |
| [AutoRemesher](https://github.com/huxingyi/autoremesher) 1.2.0 | négyszögháló | MIT |
| [Z-Anatomy](https://github.com/Z-Anatomy/Models-of-human-anatomy) | izom- és csontatlasz | CC BY-SA 4.0, egyes részei nem kereskedelmi célúak |

A felületminták az [ambientCG](https://ambientcg.com) oldalról (CC0) csak akkor töltődnek le, amikor egy anyagra először szükség van.

> A Z-Anatomy csak mintának való: a hálóját ne építsd eladásra vagy megosztásra szánt modellbe a licenc ellenőrzése nélkül.

### Külön kell telepíteni

| Program | Mire kell |
|---|---|
| [Blender](https://www.blender.org) | mindenhez |
| Freebuff Bridge (Blender-addon) | csak a nyitott Blender-ablak vezérléséhez; **nincs a repóban** |
| [UVtools](https://github.com/sn4k3/UVtools) (AGPL-3.0) | szeletelt gyantafájlok ellenőrzéséhez: `winget install PTRTECH.UVtools` |
| Bambu Studio | FDM-próbaszeleteléshez |
| Chitubox vagy más gyantás szeletelő | a gyantás modellek szeleteléséhez |

## Telepítés

**Claude Code:**

```
/plugin marketplace add wowkucko/blender-fdm_sla-skill
/plugin install blender-gyantas-nyomtatas@blender-gyantas-nyomtatas
```

**A kiegészítő csomagok letöltése** (gépenként egyszer, a repó mappájából):

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File skills\model-toolbox\scripts\setup.ps1
```

A letöltés nélkül is működik a fonat, a lánc, a kötél, a ruha és az összes nyomtatás-előkészítő szkript.

## Példák

- „Nézd meg, mi van most megnyitva a Blenderben.”
- „Építsd meg ezt a szobrot a képek alapján, gyantára.”
- „Tegyél a figurára egy köpenyt és egy hajfonatot.”
- „Vágd szét úgy, hogy ne látszódjon a varrat, és készítsd elő a Saturnra.”
- „Ellenőrizd ezt a .ctb fájlt nyomtatás előtt.”

## Korlátok

- Windowsra készült. A nyomtatási beállítások Elegoo Saturn 4 Ultra 12K és Bambu Lab P1P gépre szólnak, más nyomtatóhoz át kell írni őket.
- A `model-toolbox` csak Blender 4.4-gyel van kipróbálva.
- Az ellenőrzések geometriai számítások, nem helyettesítik a szeletelő rétegnézetét és a próbanyomtatást. Az illesztési hézagok és a támaszok terhelési értékei részben becslések.
- A ruha csak felülről ráejtett darabokra jó, szűk ruhára nem.

## Felépítés

```
.claude-plugin/          a plugin leírója
skills/
  blender-bridge/        Blender vezérlése, emberi alaptestek, ellenőrzés
  model-toolbox/         fonat, ruha, lánc, ízület, felület, izmok
  print-method/          FDM vagy gyanta?
  resin-print-prep/      gyantás előkészítés
  fdm-print-prep/        szálas előkészítés
```

## Licenc

A plugin saját kódja és leírásai [MIT-licencűek](LICENSE). Az emberi alaptestek CC0 licencűek. A telepítő szkripttel letöltött és a külön telepített programokra a saját licencük érvényes, lásd a fenti táblázatokat.
