-- gateway/lua/jwt_validate.lua

local jwt = require "resty.jwt"
local cjson = require "cjson"

-- Charger la clé publique Keycloak une seule fois (au chargement du worker)
local public_key_file = io.open("/usr/local/openresty/keys/keycloak_public_key.pem", "r")
local public_key = public_key_file:read("*all")
public_key_file:close()

local EXPECTED_ISSUER = "http://localhost:8081/realms/fleetpulse"

-- ------------------------------------------------------------
-- 1. Extraire le header Authorization
-- ------------------------------------------------------------
local auth_header = ngx.var.http_authorization

if not auth_header then
    ngx.status = 401
    ngx.header["Content-Type"] = "application/json"
    ngx.say(cjson.encode({ error = "missing_authorization_header" }))
    return ngx.exit(401)
end

local token = auth_header:match("Bearer%s+(.+)")

if not token then
    ngx.status = 401
    ngx.header["Content-Type"] = "application/json"
    ngx.say(cjson.encode({ error = "invalid_authorization_format" }))
    return ngx.exit(401)
end

-- ------------------------------------------------------------
-- 2. Vérifier la signature RS256 avec la clé publique Keycloak
--    (lua-resty-jwt vérifie réellement la signature cryptographique,
--    ce n'est PAS un simple décodage base64)
-- ------------------------------------------------------------
local jwt_obj = jwt:verify(public_key, token)

if not jwt_obj.verified then
    ngx.status = 401
    ngx.header["Content-Type"] = "application/json"
    ngx.say(cjson.encode({
        error = "invalid_token",
        reason = jwt_obj.reason or "signature verification failed"
    }))
    return ngx.exit(401)
end

-- ------------------------------------------------------------
-- 3. Vérifier l'expiration (exp) -- lua-resty-jwt le fait déjà
--    en interne pendant verify(), mais on double-vérifie explicitement
--    pour être certain et pour un message d'erreur clair
-- ------------------------------------------------------------
local claims = jwt_obj.payload

if not claims.exp or claims.exp < ngx.time() then
    ngx.status = 401
    ngx.header["Content-Type"] = "application/json"
    ngx.say(cjson.encode({ error = "token_expired" }))
    return ngx.exit(401)
end

-- ------------------------------------------------------------
-- 4. Vérifier l'issuer (bonne pratique : s'assurer que le token
--    vient bien du realm attendu)
-- ------------------------------------------------------------
if claims.iss ~= EXPECTED_ISSUER then
    ngx.status = 401
    ngx.header["Content-Type"] = "application/json"
    ngx.say(cjson.encode({ error = "invalid_issuer" }))
    return ngx.exit(401)
end

-- ------------------------------------------------------------
-- 5. Extraire le "sub" et le stocker dans le CONTEXTE de la requête
--    (ngx.ctx), PAS dans un header HTTP -- ngx.ctx n'est jamais
--    accessible ni modifiable par le client, contrairement à un
--    header qu'un utilisateur malveillant pourrait falsifier.
-- ------------------------------------------------------------
if not claims.sub then
    ngx.status = 401
    ngx.header["Content-Type"] = "application/json"
    ngx.say(cjson.encode({ error = "missing_sub_claim" }))
    return ngx.exit(401)
end

ngx.ctx.jwt_sub = claims.sub

-- Header purement informatif pour les logs (jamais utilisé pour la
-- décision de sécurité elle-même -- voir rate_limit.lua qui lit
-- ngx.ctx.jwt_sub, pas un header)
ngx.var.http_x_authenticated_user = claims.sub