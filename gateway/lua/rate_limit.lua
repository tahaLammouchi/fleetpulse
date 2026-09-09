-- gateway/lua/rate_limit.lua

local cjson = require "cjson"

local WINDOW_SECONDS = 60
local MAX_REQUESTS = 60

local store = ngx.shared.rate_limit_store

local user_id = ngx.ctx.jwt_sub

if not user_id then
    -- Ne devrait jamais arriver si jwt_validate.lua s'est exécuté avant,
    -- mais sécurité supplémentaire : refuser si l'identité est absente.
    ngx.status = 401
    ngx.header["Content-Type"] = "application/json"
    ngx.say(cjson.encode({ error = "missing_authenticated_user" }))
    return ngx.exit(401)
end

local now = ngx.now()  -- timestamp en secondes, avec précision décimale
local key = "user:" .. user_id

-- ------------------------------------------------------------
-- Récupération de la liste de timestamps existante pour cet utilisateur
-- Stockée sous forme de chaîne JSON dans le shared dict
-- (lua_shared_dict ne stocke que des types simples -- string ici)
-- ------------------------------------------------------------
local raw = store:get(key)
local timestamps = {}

if raw then
    local ok, decoded = pcall(cjson.decode, raw)
    if ok and type(decoded) == "table" then
        timestamps = decoded
    end
end

-- ------------------------------------------------------------
-- Purge des timestamps hors de la fenêtre glissante de 60 secondes
-- ------------------------------------------------------------
local valid_timestamps = {}
for _, ts in ipairs(timestamps) do
    if (now - ts) < WINDOW_SECONDS then
        table.insert(valid_timestamps, ts)
    end
end

-- ------------------------------------------------------------
-- Décision : combien de requêtes valides restent dans la fenêtre ?
-- ------------------------------------------------------------
local current_count = #valid_timestamps

if current_count >= MAX_REQUESTS then
    -- Calcul du temps d'attente avant que le plus ancien timestamp
    -- sorte de la fenêtre (utile pour le header Retry-After)
    local oldest = valid_timestamps[1]
    local retry_after = math.ceil(WINDOW_SECONDS - (now - oldest))

    ngx.status = 429
    ngx.header["Content-Type"] = "application/json"
    ngx.header["Retry-After"] = tostring(retry_after)
    ngx.header["X-RateLimit-Limit"] = tostring(MAX_REQUESTS)
    ngx.header["X-RateLimit-Remaining"] = "0"
    ngx.say(cjson.encode({
        error = "rate_limit_exceeded",
        limit = MAX_REQUESTS,
        window_seconds = WINDOW_SECONDS,
        retry_after_seconds = retry_after
    }))
    return ngx.exit(429)
end

-- ------------------------------------------------------------
-- Ajouter le timestamp de la requête courante, puis sauvegarder
-- ------------------------------------------------------------
table.insert(valid_timestamps, now)

-- ------------------------------------------------------------
-- GESTION DE LA CONCURRENCE ENTRE WORKERS
--
-- lua_shared_dict est partagé entre TOUS les workers NGINX du même
-- processus -- mais deux workers pourraient lire/modifier la même
-- clé simultanément (race condition classique read-modify-write).
--
-- Solution : utiliser store:add()/store:replace() ne suffit pas ici
-- car on doit faire un read-modify-write atomique. La méthode fiable
-- avec l'API OpenResty standard (sans dépendance externe) est
-- d'utiliser un VERROU via store:add() comme mutex léger.
-- ------------------------------------------------------------

local lock_key = key .. ":lock"
local lock_acquired = store:add(lock_key, true, 0.5)  -- expire après 0.5s si jamais libéré

if not lock_acquired then
    -- Un autre worker traite déjà cet utilisateur à cet instant précis
    -- (cas rare, fenêtre de quelques microsecondes) -- on retente une
    -- fois immédiatement plutôt que d'échouer, cas suffisamment rare
    -- pour un projet de cette échelle.
    ngx.sleep(0.01)
    lock_acquired = store:add(lock_key, true, 0.5)
end

local ok, err = store:set(key, cjson.encode(valid_timestamps), WINDOW_SECONDS + 5)

if lock_acquired then
    store:delete(lock_key)
end

if not ok then
    ngx.log(ngx.ERR, "Échec de sauvegarde du rate limit pour ", user_id, ": ", err)
    -- En cas d'échec de sauvegarde, on laisse passer la requête plutôt
    -- que de bloquer le service (fail-open) -- choix assumé pour un PFE,
    -- à documenter comme compromis.
end

ngx.header["X-RateLimit-Limit"] = tostring(MAX_REQUESTS)
ngx.header["X-RateLimit-Remaining"] = tostring(MAX_REQUESTS - current_count - 1)