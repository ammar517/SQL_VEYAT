# -*- coding: utf-8 -*-
"""SQL_VEYAT v303 — API Security Scanner
REST/GraphQL/Swagger endpoint tespiti + güvenlik kontrolü.
"""
import re
import json as _json
import time
import core
import config as CFG

R = "\033[91m"; G = "\033[92m"; Y = "\033[93m"; C = "\033[96m"; W = "\033[0m"

# ══════════════════════════════════════════════════════════════════
# Bilinen API endpoint yolları
# ══════════════════════════════════════════════════════════════════

SWAGGER_YOLLARI = [
    "/swagger.json", "/swagger.yaml", "/swagger/v1/swagger.json",
    "/openapi.json", "/openapi.yaml",
    "/api/swagger.json", "/api/swagger.yaml",
    "/api/v1/swagger.json", "/api/v2/swagger.json", "/api/v3/swagger.json",
    "/api-docs", "/api-docs.json",
    "/v1/swagger.json", "/v2/swagger.json",
    "/docs/swagger.json",
]

GRAPHQL_YOLLARI = [
    "/graphql", "/graphql/", "/graphiql",
    "/api/graphql", "/v1/graphql",
    "/gql", "/query",
]

ACTUATOR_YOLLARI = [
    "/actuator", "/actuator/env", "/actuator/health",
    "/actuator/info", "/actuator/metrics", "/actuator/mappings",
    "/actuator/beans", "/actuator/configprops",
]

REST_PROBE_YOLLARI = [
    "/api/", "/api/v1/", "/api/v2/",
    "/api/users", "/api/user", "/api/admin",
    "/api/config", "/api/settings",
    "/api/health", "/api/status", "/api/ping",
    "/api/token", "/api/auth", "/api/login",
    "/rest/", "/wp-json/", "/wp-json/wp/v2/",
    "/.well-known/openid-configuration",
    "/oauth2/authorize", "/.well-known/oauth-authorization-server",
]

# Kimlik doğrulama atlatma testleri
AUTH_BYPASS_HEADERS = [
    {"X-Original-URL": "/admin"},
    {"X-Rewrite-URL": "/admin"},
    {"X-Forwarded-For": "127.0.0.1"},
    {"X-Custom-IP-Authorization": "127.0.0.1"},
    {"X-Forwarded-Host": "localhost"},
]


class APIScanner:
    """REST / GraphQL / Swagger API güvenlik tarayıcısı."""

    def __init__(self, parsed, out_dir, durum=None):
        self.parsed  = parsed
        self.out_dir = out_dir
        self.durum   = durum
        self.host    = parsed.netloc.split(":")[0]
        self.base    = f"{parsed.scheme}://{parsed.netloc}"
        self.htt     = core.Htt(self.base)
        self.bulgular: list[dict] = []

    def _log(self, tag, metin):
        core.log(metin)
        if self.durum:
            self.durum.log(tag, metin)

    # ── Swagger / OpenAPI ─────────────────────────────────────────
    def swagger_tara(self) -> list[dict]:
        self._log("API", "Swagger / OpenAPI endpoint taranıyor...")
        for yol in SWAGGER_YOLLARI:
            r = self.htt.get(yol)
            if not r or r.status_code != 200:
                continue
            ct = r.headers.get("Content-Type", "")
            if "html" in ct.lower():
                continue
            try:
                veri = _json.loads(r.content[:50000])
            except Exception:
                continue

            # Endpoint listesini çıkar
            endpointler = []
            yollar = veri.get("paths", {})
            for ep, metotlar in list(yollar.items())[:30]:
                for metot in metotlar:
                    endpointler.append(f"{metot.upper()} {ep}")

            bilgi = {
                "tur":        "swagger_openapi",
                "yol":        yol,
                "baslik":     veri.get("info", {}).get("title", "?"),
                "versiyon":   veri.get("info", {}).get("version", "?"),
                "endpoint_sayisi": len(yollar),
                "ornek_endpointler": endpointler[:10],
                "risk":       "ORTA",
                "cvss":       5.3,
            }
            self.bulgular.append(bilgi)
            self._log("API", f"  SWAGGER BULUNDU: {yol} — {len(yollar)} endpoint")
        return self.bulgular

    # ── GraphQL ───────────────────────────────────────────────────
    def graphql_tara(self) -> list[dict]:
        self._log("API", "GraphQL endpoint taranıyor...")
        introspection_query = {
            "query": "{ __schema { types { name } } }"
        }
        for yol in GRAPHQL_YOLLARI:
            # GET dene
            r = self.htt.get(yol)
            if r and r.status_code == 200 and "graphql" in r.text.lower():
                self._graphql_introspect(yol, introspection_query)
                continue
            # POST ile introspection dene
            try:
                import requests
                full_url = self.base.rstrip("/") + yol
                rp = requests.post(full_url, json=introspection_query,
                                   timeout=CFG.TIMEOUT_HTTP,
                                   headers={"Content-Type": "application/json"})
                if rp.status_code == 200:
                    veri = rp.json()
                    if "__schema" in str(veri):
                        tipler = [
                            t["name"] for t in
                            veri.get("data", {}).get("__schema", {}).get("types", [])
                            if not t["name"].startswith("__")
                        ]
                        bilgi = {
                            "tur":    "graphql_introspection",
                            "yol":    yol,
                            "tipler": tipler[:15],
                            "risk":   "YÜKSEK",
                            "cvss":   7.5,
                            "aciklama": "GraphQL introspection açık — şema sızdırılabilir",
                        }
                        self.bulgular.append(bilgi)
                        self._log("API", f"  GRAPHQL İNTROSPECTION AÇIK: {yol}")
            except Exception:
                pass
        return self.bulgular

    def _graphql_introspect(self, yol, sorgu):
        pass  # GET ile yakalandı, POST için yukarıda işleniyor

    # ── Spring Boot Actuator ──────────────────────────────────────
    def actuator_tara(self) -> list[dict]:
        self._log("API", "Spring Boot Actuator taranıyor...")
        for yol in ACTUATOR_YOLLARI:
            r = self.htt.get(yol)
            if not r or r.status_code != 200:
                continue
            ct = r.headers.get("Content-Type", "")
            if "html" in ct.lower():
                continue
            bilgi = {
                "tur":    "actuator",
                "yol":    yol,
                "boyut":  len(r.content),
                "risk":   "YÜKSEK",
                "cvss":   7.5,
                "aciklama": "Spring Boot Actuator dışarıya açık — ortam bilgisi sızdırılabilir",
            }
            self.bulgular.append(bilgi)
            self._log("API", f"  ACTUATOR AÇIK: {yol}")
        return self.bulgular

    # ── REST endpoint probe ───────────────────────────────────────
    def rest_probe(self) -> list[dict]:
        self._log("API", "REST endpoint probe taranıyor...")
        for yol in REST_PROBE_YOLLARI:
            r = self.htt.get(yol)
            if not r or r.status_code not in (200, 401, 403):
                continue
            ct = r.headers.get("Content-Type", "")
            if "json" not in ct.lower() and "xml" not in ct.lower():
                continue
            durum = "açık" if r.status_code == 200 else "kimlik_korumalı"
            bilgi = {
                "tur":    "rest_endpoint",
                "yol":    yol,
                "http":   r.status_code,
                "durum":  durum,
                "risk":   "ORTA" if durum == "kimlik_korumalı" else "YÜKSEK",
                "cvss":   5.3 if durum == "kimlik_korumalı" else 7.5,
            }
            self.bulgular.append(bilgi)
            self._log("API", f"  REST: {yol} → {r.status_code} ({durum})")
        return self.bulgular

    # ── Auth bypass ───────────────────────────────────────────────
    def auth_bypass_dene(self) -> list[dict]:
        self._log("API", "HTTP başlığı ile auth bypass deneniyor...")
        import requests
        for ekstra_header in AUTH_BYPASS_HEADERS:
            try:
                full_url = self.base.rstrip("/") + "/admin"
                birlesik = dict(core.HEADERS)
                birlesik.update(ekstra_header)
                r = requests.get(full_url, headers=birlesik,
                                 timeout=CFG.TIMEOUT_HTTP, allow_redirects=False)
                if r.status_code == 200:
                    bilgi = {
                        "tur":      "auth_bypass",
                        "header":   ekstra_header,
                        "yol":      "/admin",
                        "risk":     "KRİTİK",
                        "cvss":     9.1,
                        "aciklama": f"Auth bypass: {list(ekstra_header.keys())[0]} başlığıyla /admin erişildi",
                    }
                    self.bulgular.append(bilgi)
                    self._log("API", f"  AUTH BYPASS: {ekstra_header}")
            except Exception:
                pass
            time.sleep(0.2)
        return self.bulgular

    # ── Tam tarama ────────────────────────────────────────────────
    def tam_tara(self) -> list[dict]:
        self.swagger_tara()
        self.graphql_tara()
        self.actuator_tara()
        self.rest_probe()
        self.auth_bypass_dene()
        self._log("API", f"API tarama tamamlandı: {len(self.bulgular)} bulgu")
        return self.bulgular
