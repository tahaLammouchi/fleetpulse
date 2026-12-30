# FleetPulse — Filtres des API par modèle

> Référence des filtres disponibles sur les endpoints de liste du `fleet-api`.

Tous les filtres sont des **query params optionnels** et se combinent en **ET** (AND) :
un paramètre absent ou vide est simplement ignoré. Les listes sont paginées via
`page`, `size`, `sort` (Spring Data Pageable).

---

## Vue d'ensemble

| Modèle (entité) | Endpoint de liste | Filtres exposés |
|---|---|---|
| **Vehicle** | `GET /api/vehicles` | `search`, `fleetId`, `vehicleType`, `brand`, `model`, `status`, `fuelType`, `gearboxType` |
| **Fleet** | `GET /api/fleets` | `search` |
| **Alert** | `GET /api/alerts` | `status`, `vehicleId`, `fleetId` |
| **Intervention** | `GET /api/interventions` | `status`, `vehicleId`, `technicianId`, `fleetId` |
| **AppUser** | `GET /api/users` | `search`, `role`, `status` |
| **NotificationHistory** | `GET /api/notifications-history` | `alertId`, `status`, `fleetId` |

Les endpoints « my-* » (scopés au gestionnaire de flotte connecté) exposent les
mêmes filtres + une **restriction implicite** sur le manager (détail ci-dessous).

---

## 1. Vehicle (`VehicleController`)

### `GET /api/vehicles` — liste (Admin, Fleet Manager)

| Filtre | Type | Description |
|---|---|---|
| `search` | `string` | Correspondance partielle (LIKE, insensible à la casse) sur la **plaque d'immatriculation** (`licensePlate`) |
| `fleetId` | `UUID` | Égalité sur la flotte (`vehicle.fleet.id`) |
| `vehicleType` | `VehicleType` | Égalité sur le type de véhicule — `VAN`, `TRUCK`, `CAR` |
| `brand` | `string` | Égalité (insensible à la casse) sur la marque |
| `model` | `string` | Égalité (insensible à la casse) sur le modèle |
| `status` | `VehicleStatus` | Égalité sur le statut — `ACTIVE`, `MAINTENANCE`, `DECOMMISSIONED` |
| `fuelType` | `FuelType` | Égalité sur le carburant — `DIESEL`, `PETROL`, `HYBRID`, `ELECTRIC` |
| `gearboxType` | `GearboxType` | Égalité sur la boîte de vitesses — `MANUAL`, `AUTOMATIC` |

Tri par défaut : `registeredAt DESC`.

### `GET /api/vehicles/my-fleet-vehicles` — liste du manager (Fleet Manager)

Mêmes filtres que ci-dessus + restriction implicite `managerId` résolue depuis le
JWT (via `VehicleSpecifications.hasManagerId`). Le paramètre `fleetId` ne peut
cibler qu'une flotte gérée par l'utilisateur connecté.

---

## 2. Fleet (`FleetController`)

### `GET /api/fleets` — liste (Admin, Fleet Manager)

| Filtre | Type | Description |
|---|---|---|
| `search` | `string` | Correspondance partielle (LIKE, insensible à la casse) sur le **nom** de la flotte |

Tri par défaut : `createdAt DESC`.

### `GET /api/fleets/my-fleets` — liste du manager (Fleet Manager)

Filtre `search` identique + restriction implicite `managerId` depuis le JWT.

---

## 3. Alert (`AlertController`)

### `GET /api/alerts` — liste (Admin, Fleet Manager)

| Filtre | Type | Description |
|---|---|---|
| `status` | `List<AlertStatus>` | IN sur les statuts (répétable : `?status=NEW&status=ACKNOWLEDGED`) — `NEW`, `ACKNOWLEDGED`, `RESOLVED` |
| `vehicleId` | `UUID` | Égalité sur le véhicule (`alert.vehicle.id`) |
| `fleetId` | `UUID` | Égalité sur la flotte du véhicule (`alert.vehicle.fleet.id`) |

Tri par défaut : `triggeredAt DESC`.

### Endpoints dérivés

| Endpoint | Filtres additionnels | Restriction implicite |
|---|---|---|
| `GET /api/alerts/acknowledged` | `status`, `vehicleId` | `acknowledgedBy` = gestionnaire depuis le JWT |
| `GET /api/alerts/my-fleet-alerts` | `status`, `vehicleId`, `fleetId` | `managerId` = gestionnaire depuis le JWT |

---

## 4. Intervention (`InterventionController`)

### `GET /api/interventions` — liste (Admin, Fleet Manager)

| Filtre | Type | Description |
|---|---|---|
| `status` | `InterventionStatus` | Égalité sur le statut — `OPEN`, `IN_PROGRESS`, `CLOSED` |
| `vehicleId` | `UUID` | Égalité sur le véhicule (`intervention.vehicle.id`) |
| `technicianId` | `UUID` | Égalité sur le technicien (`intervention.technician.id`) |
| `fleetId` | `UUID` | Égalité sur la flotte du véhicule |

Tri par défaut : `openedAt DESC`.

### `GET /api/interventions/by-alert`

| Filtre | Type | Description |
|---|---|---|
| `alertId` | `UUID` | **Obligatoire** — égalité sur l'alerte liée |
| `status` | `InterventionStatus` | Égalité sur le statut |
| `technicianId` | `UUID` | Égalité sur le technicien |

### Endpoints dérivés

| Endpoint | Filtres additionnels | Restriction implicite |
|---|---|---|
| `GET /api/interventions/assigned-to-me` | `status` | `technicianId` = technicien depuis le JWT |
| `GET /api/interventions/my-fleet-interventions` | `status`, `vehicleId`, `technicianId`, `fleetId` | `managerId` = gestionnaire depuis le JWT |

---

## 5. AppUser (`UserController`)

### `GET /api/users` — liste (Admin)

| Filtre | Type | Description |
|---|---|---|
| `search` | `string` | Correspondance partielle sur **nom** OU **email** (LIKE, insensible à la casse) |
| `role` | `UserRole` | Égalité sur le rôle — `FLEET_MANAGER`, `TECHNICIAN`, `ADMIN` |
| `status` | `UserStatus` | Égalité sur le statut — `ENABLED`, `DISABLED` |

Tri par défaut : `createdAt DESC`.

---

## 6. NotificationHistory (`NotificationHistoryController`)

### `GET /api/notifications-history` — liste (Admin, Fleet Manager)

| Filtre | Type | Description |
|---|---|---|
| `alertId` | `UUID` | Égalité sur l'alerte liée (`notificationHistory.alert.id`) |
| `status` | `NotificationStatus` | Égalité sur le statut — `SENT`, `FAILED` |
| `fleetId` | `UUID` | Égalité sur la flotte du véhicule de l'alerte |

Tri par défaut : `sentAt DESC`.

### `GET /api/notifications-history/my-fleet-notifications` — liste du manager (Fleet Manager)

Filtres identiques (`alertId`, `status`, `fleetId`) + restriction implicite
`managerId` depuis le JWT.

---

## Implémentation

Les filtres sont définis dans `specification/*.java` (Spring Data JPA `Specification`),
composés en chaîne dans les `service/*Service.java` et exposés par les contrôleurs
`web/controller/*Controller.java`.

- `AlertSpecifications.hasFleetId` — `specification/AlertSpecifications.java:36`
- `InterventionSpecifications.hasFleetId` — `specification/InterventionSpecifications.java:47`
- `NotificationHistorySpecifications.hasFleetId` — `specification/NotificationHistorySpecifications.java:29`
- `VehicleSpecifications.*` (dont `hasFuelType` / `hasGearboxType`) — `specification/VehicleSpecifications.java`
- `FleetSpecifications` / `AppUserSpecifications` — `specification/`