"""API routers."""

from fastapi import APIRouter

from src.api.accounts import router as accounts_router
from src.api.annotations import router as annotations_router
from src.api.bookmarks import router as bookmarks_router
from src.api.capacity import router as capacity_router
from src.api.compliance import router as compliance_router
from src.api.containers import router as containers_router
from src.api.costs import router as costs_router
from src.api.dr import router as dr_router
from src.api.drift import router as drift_router
from src.api.finops import router as finops_router
from src.api.health import router as health_router
from src.api.incidents import router as incidents_router
from src.api.network import router as network_router
from src.api.regions import router as regions_router
from src.api.resources import router as resources_router
from src.api.search import router as search_router
from src.api.security import router as security_router
from src.api.tags import router as tags_router

api_router = APIRouter(prefix="/api")
api_router.include_router(health_router)
api_router.include_router(regions_router)
api_router.include_router(resources_router)
api_router.include_router(accounts_router)
api_router.include_router(costs_router)
api_router.include_router(security_router)
api_router.include_router(tags_router)
api_router.include_router(search_router)
api_router.include_router(annotations_router)
api_router.include_router(bookmarks_router)
api_router.include_router(finops_router)
api_router.include_router(compliance_router)
api_router.include_router(drift_router)
api_router.include_router(incidents_router)
api_router.include_router(containers_router)
api_router.include_router(network_router)
api_router.include_router(capacity_router)
api_router.include_router(dr_router)
