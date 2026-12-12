"""Regression tests for structural, LLM, MCP, agent, and workflow fixes."""
import pytest
from fastapi.testclient import TestClient

from ai_service.main import app
from ai_service.agents.budget_agent import BudgetAgent
from ai_service.agents.companion_agent import _detect_expense_intent
from ai_service.agents.critic_agent import CriticAgent
from ai_service.agents.planner_agent import PlannerAgent
from ai_service.agents.route_agent import solve_itinerary_timeline
from ai_service.agents.writer_agent import WriterAgent
from ai_service.config.settings import settings
from ai_service.mcp_server.tools import save_itinerary, store_agent_log, update_itinerary
from ai_service.mcp_server.tools.itinerary_tools import get_itinerary
from ai_service.schemas.domain import TripRequest, WorkflowState
from ai_service.services.llm_service import llm_service
from ai_service.services.providers.base_provider import BaseProvider
from ai_service.workflows.chat_workflow import ChatWorkflow
from ai_service.workflows.detailed_itinerary_workflow import DetailedItineraryWorkflow
from ai_service.workflows.trip_overview_workflow import TripOverviewWorkflow


client = TestClient(app)


def test_mcp_tool_imports_and_logs_endpoint():
    assert callable(save_itinerary)
    assert callable(update_itinerary)
    assert callable(store_agent_log)
    resp = client.get("/api/v1/mcp/logs")
    assert resp.status_code == 200
    assert resp.json()["success"] is True


def test_expense_endpoint_validates_negative_amount():
    resp = client.post(
        "/api/v1/ai/expenses/add",
        json={"trip_id": "t1", "amount": -50, "category": "Food"},
    )
    assert resp.status_code == 422


@pytest.mark.anyio
async def test_llm_service_forwards_structured_json_flag():
    captured: dict = {}

    class CaptureProvider(BaseProvider):
        async def generate(self, prompt: str, system_instruction: str | None = None, **kwargs) -> str:
            captured.update(kwargs)
            return '{"ok": true}'

        def validate_response(self, response: str) -> bool:
            return True

        def estimate_tokens(self, text: str) -> int:
            return len(text) // 4

    llm_service.providers["capture"] = CaptureProvider()
    old_provider = settings.llm_provider
    settings.llm_provider = "capture"
    try:
        res = await llm_service.generate_response("hello", structured_json=True, retries=1)
        assert res == '{"ok": true}'
        assert captured.get("structured_json") is True
    finally:
        settings.llm_provider = old_provider
        llm_service.providers.pop("capture", None)


@pytest.mark.anyio
async def test_budget_critic_writer_consume_by_day_outputs():
    trip = TripRequest(
        destination="Delhi",
        startDate="2026-06-21",
        endDate="2026-06-22",
        totalBudget=5000.0,
    )
    state = WorkflowState(
        tripId="contract-test",
        tripDetails=trip,
        context={
            "stay_result": {"staySuggestion": {"nights": 2, "options": [{"name": "Test Stay", "pricePerNight": 1000.0}]}},
            "route_result": {
                "activitiesByDay": {
                    "1": [
                        {"title": "Visit A", "cost": 100.0, "isIndoor": False},
                        {"title": "Visit B", "cost": 200.0, "isIndoor": False},
                    ]
                },
                "routeSummary": {"firstLegCost": 40.0},
            },
            "food_result": {
                "foodSuggestionsByDay": {
                    "1": [{"mealType": "Lunch", "restaurantName": "Cafe X", "averagePrice": 350}]
                }
            },
            "weather_result": {"needsDetour": True},
        },
    )

    budget_res = await BudgetAgent().run(state)
    breakdown = budget_res.details["budgetBreakdown"]
    assert breakdown["activities"] == 300.0
    assert breakdown["food"] == 350.0
    assert breakdown["transport"] == 40.0
    assert breakdown["stay"] == 2000.0

    state.context["budget_result"] = budget_res.details
    critic_res = await CriticAgent().run(state)
    assert critic_res.details["activitiesReviewed"] == 2
    assert critic_res.details["auditPassed"] is False

    await WriterAgent().run(state)
    stored = get_itinerary("contract-test")
    assert stored["days"]["1"]["activities"][0]["title"] == "Visit A"
    assert stored["days"]["1"]["foodSuggestions"][0]["restaurantName"] == "Cafe X"


@pytest.mark.anyio
async def test_chat_workflow_preserves_existing_itinerary():
    await save_itinerary(
        trip_id="chat-preserve",
        days=[{"dayNumber": 1, "summary": "Original Plan", "activities": [{"title": "Original Stop"}]}],
    )
    wf = ChatWorkflow()
    trip = TripRequest(destination="Delhi", startDate="2026-06-21", endDate="2026-06-22", totalBudget=4000.0)
    state = wf.initialize_state(trip_id="chat-preserve", trip_details=trip, context={"message": "Hello"})
    await wf.execute(state)
    stored = get_itinerary("chat-preserve")
    assert stored["days"]["1"]["summary"] == "Original Plan"


@pytest.mark.anyio
async def test_overview_duration_and_detailed_budget_output():
    trip = TripRequest(destination="Delhi", startDate="2026-06-21", endDate="2026-06-23", totalBudget=8000.0)
    ov = TripOverviewWorkflow()
    ov_state = await ov.execute(ov.initialize_state("ov-days", trip))
    assert ov_state.context["output"]["durationDays"] == 3

    det = DetailedItineraryWorkflow()
    det_state = await det.execute(det.initialize_state("det-budget", trip))
    assert det_state.context["output"]["budgetBreakdown"] is not None
    assert "audit" in det_state.context["output"]


@pytest.mark.anyio
async def test_places_to_avoid_respected_by_planner():
    trip = TripRequest(
        destination="Delhi",
        startDate="2026-06-21",
        endDate="2026-06-21",
        totalBudget=4000.0,
        placesToAvoid=["India Gate"],
    )
    state = WorkflowState(tripId="avoid-test", tripDetails=trip)
    res = await PlannerAgent().run(state)
    assert res.details["highLevelPlan"][0]["primaryAttraction"] != "India Gate"


def test_companion_expense_category_avoids_substring_false_positive():
    parsed = _detect_expense_intent("add 100 rs for weather gear")
    assert parsed is not None
    assert parsed["category"] == "Miscellaneous"


def test_solve_itinerary_timeline_does_not_mutate_input():
    places = [{"name": "Spot A", "location": "Loc A"}]
    solve_itinerary_timeline(places, {"lat": 28.6, "lng": 77.2})
    assert "lat" not in places[0]
    assert "lng" not in places[0]
