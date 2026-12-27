"""
Copyright © Devin B. Royal. All Rights Reserved.

Tests for J1K-AAB-001 — AI Agency Business-in-a-Box
"""
import sys
import os
from decimal import Decimal

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src", "core"))

from agency_engine import (
    AgencyEngine,
    AgencyStore,
    AutomationTemplateLibrary,
    ProposalStatus,
    InvoiceStatus,
    ProjectStatus,
    DEFAULT_SERVICES,
)

import pytest


@pytest.fixture
def engine():
    return AgencyEngine(store=AgencyStore())


@pytest.fixture
def setup_engine(engine):
    engine.setup_agency(
        name="Royal AI Agency",
        owner_name="Devin Royal",
        email="devin@royalagency.com",
        phone="555-999-0000",
        tagline="AI-Powered Business Solutions",
        specializations=["chatbots", "automation", "analytics"],
    )
    return engine


@pytest.fixture
def client(setup_engine):
    return setup_engine.add_client(
        name="Acme Corp",
        contact_name="John Smith",
        email="john@acme.com",
        phone="555-100-2000",
        company="Acme Corp",
        industry="manufacturing",
    )


# ---------------------------------------------------------------------------
# Agency setup
# ---------------------------------------------------------------------------

def test_setup_agency(engine):
    profile = engine.setup_agency(
        name="TestAgency",
        owner_name="Jane Doe",
        email="jane@test.com",
    )
    assert profile.agency_id.startswith("agency_")
    assert profile.name == "TestAgency"
    assert profile.owner_name == "Jane Doe"


def test_setup_agency_invalid_email(engine):
    with pytest.raises(ValueError, match="Invalid email"):
        engine.setup_agency("Agency", "Owner", "not-email")


def test_get_agency_profile(setup_engine):
    profile = setup_engine.get_agency_profile()
    assert profile is not None
    assert profile.name == "Royal AI Agency"


# ---------------------------------------------------------------------------
# Service catalog
# ---------------------------------------------------------------------------

def test_default_services_loaded(engine):
    services = engine.list_services()
    assert len(services) == len(DEFAULT_SERVICES)


def test_add_custom_service(setup_engine):
    svc = setup_engine.add_service(
        name="Custom AI Training",
        service_type="custom",
        description="Custom ML model training",
        base_price="8000.00",
        deliverables=["Trained model", "Documentation"],
    )
    assert svc.service_id.startswith("svc_")
    assert svc.price() == Decimal("8000.00")


def test_negative_service_price(setup_engine):
    with pytest.raises(ValueError, match="negative"):
        setup_engine.add_service("Bad", "custom", "desc", "-100.00")


# ---------------------------------------------------------------------------
# Client management
# ---------------------------------------------------------------------------

def test_add_client(setup_engine):
    c = setup_engine.add_client("Beta Inc", "Bob", "bob@beta.com")
    assert c.client_id.startswith("client_")
    assert c.email == "bob@beta.com"


def test_add_client_invalid_email(setup_engine):
    with pytest.raises(ValueError, match="Invalid email"):
        setup_engine.add_client("X", "Y", "bad-email")


def test_list_clients(setup_engine, client):
    clients = setup_engine.list_clients()
    assert any(c.client_id == client.client_id for c in clients)


def test_get_client(setup_engine, client):
    found = setup_engine.get_client(client.client_id)
    assert found is not None
    assert found.name == "Acme Corp"


# ---------------------------------------------------------------------------
# Proposals
# ---------------------------------------------------------------------------

def test_create_proposal(setup_engine, client):
    proposal = setup_engine.create_proposal(
        client_id=client.client_id,
        title="AI Chatbot Project",
        line_items=[
            {"service_id": "svc_1", "service_name": "AI Chatbot", "quantity": 1, "unit_price": "2500.00"},
            {"service_id": "svc_2", "service_name": "Integration", "quantity": 2, "unit_price": "750.00"},
        ],
        notes="30-day delivery",
    )
    assert proposal.proposal_id.startswith("prop_")
    assert proposal.total() == Decimal("4000.00")
    assert proposal.status == ProposalStatus.DRAFT


def test_proposal_total_decimal(setup_engine, client):
    proposal = setup_engine.create_proposal(
        client_id=client.client_id,
        title="Test",
        line_items=[
            {"service_id": "s1", "service_name": "X", "quantity": 3, "unit_price": "333.33"},
        ],
    )
    # 3 × 333.33 = 999.99
    assert proposal.total() == Decimal("999.99")


def test_update_proposal_status(setup_engine, client):
    proposal = setup_engine.create_proposal(
        client_id=client.client_id,
        title="Status Test",
        line_items=[{"service_id": "s", "service_name": "S", "quantity": 1, "unit_price": "100.00"}],
    )
    updated = setup_engine.update_proposal_status(proposal.proposal_id, ProposalStatus.SENT)
    assert updated.status == ProposalStatus.SENT


def test_update_proposal_invalid_status(setup_engine, client):
    proposal = setup_engine.create_proposal(
        client_id=client.client_id, title="X",
        line_items=[{"service_id": "s", "service_name": "S", "quantity": 1, "unit_price": "100.00"}],
    )
    with pytest.raises(ValueError, match="Invalid status"):
        setup_engine.update_proposal_status(proposal.proposal_id, "flying")


def test_generate_proposal_text(setup_engine, client):
    proposal = setup_engine.create_proposal(
        client_id=client.client_id,
        title="Text Proposal",
        line_items=[{"service_id": "s", "service_name": "AI Work", "quantity": 1, "unit_price": "5000.00"}],
        notes="Kick off ASAP",
    )
    text = setup_engine.generate_proposal_text(proposal.proposal_id)
    assert "Text Proposal" in text
    assert "Acme Corp" in text
    assert "5000.00" in text
    assert "Copyright" in text


def test_create_proposal_bad_client(setup_engine):
    with pytest.raises(ValueError, match="Client not found"):
        setup_engine.create_proposal("bad_id", "X", [])


# ---------------------------------------------------------------------------
# Invoicing
# ---------------------------------------------------------------------------

def test_create_invoice_from_proposal(setup_engine, client):
    proposal = setup_engine.create_proposal(
        client_id=client.client_id,
        title="Invoice Proposal",
        line_items=[{"service_id": "s", "service_name": "Service", "quantity": 1, "unit_price": "3000.00"}],
    )
    invoice = setup_engine.create_invoice_from_proposal(proposal.proposal_id)
    assert invoice.invoice_id.startswith("inv_")
    assert invoice.total() == Decimal("3000.00")
    assert invoice.status == InvoiceStatus.DRAFT


def test_mark_invoice_paid(setup_engine, client):
    proposal = setup_engine.create_proposal(
        client_id=client.client_id,
        title="Pay me",
        line_items=[{"service_id": "s", "service_name": "S", "quantity": 1, "unit_price": "1500.00"}],
    )
    invoice = setup_engine.create_invoice_from_proposal(proposal.proposal_id)
    paid = setup_engine.mark_invoice_paid(invoice.invoice_id)
    assert paid.status == InvoiceStatus.PAID
    assert paid.paid_at is not None


def test_mark_nonexistent_invoice_paid(setup_engine):
    with pytest.raises(ValueError, match="Invoice not found"):
        setup_engine.mark_invoice_paid("inv_ghost")


# ---------------------------------------------------------------------------
# Projects
# ---------------------------------------------------------------------------

def test_create_project(setup_engine, client):
    project = setup_engine.create_project(
        client_id=client.client_id,
        name="Chatbot MVP",
        deliverables=["Trained bot", "Docs"],
    )
    assert project.project_id.startswith("proj_")
    assert project.status == ProjectStatus.DISCOVERY


def test_advance_project(setup_engine, client):
    project = setup_engine.create_project(client.client_id, "Advance Test")
    assert project.status == ProjectStatus.DISCOVERY
    p1 = setup_engine.advance_project(project.project_id)
    assert p1.status == ProjectStatus.IN_PROGRESS
    p2 = setup_engine.advance_project(project.project_id)
    assert p2.status == ProjectStatus.REVIEW
    p3 = setup_engine.advance_project(project.project_id)
    assert p3.status == ProjectStatus.COMPLETED


def test_create_project_bad_client(setup_engine):
    with pytest.raises(ValueError, match="Client not found"):
        setup_engine.create_project("bad_id", "X")


# ---------------------------------------------------------------------------
# Revenue summary
# ---------------------------------------------------------------------------

def test_revenue_summary_empty(setup_engine):
    summary = setup_engine.revenue_summary()
    assert summary["total_invoiced"] == "0.00"
    assert summary["total_paid"] == "0.00"


def test_revenue_summary_with_invoices(setup_engine, client):
    p1 = setup_engine.create_proposal(
        client_id=client.client_id, title="P1",
        line_items=[{"service_id": "s", "service_name": "S", "quantity": 1, "unit_price": "1000.00"}],
    )
    p2 = setup_engine.create_proposal(
        client_id=client.client_id, title="P2",
        line_items=[{"service_id": "s", "service_name": "S", "quantity": 1, "unit_price": "2000.00"}],
    )
    inv1 = setup_engine.create_invoice_from_proposal(p1.proposal_id)
    inv2 = setup_engine.create_invoice_from_proposal(p2.proposal_id)
    setup_engine.mark_invoice_paid(inv1.invoice_id)

    summary = setup_engine.revenue_summary()
    assert Decimal(summary["total_invoiced"]) == Decimal("3000.00")
    assert Decimal(summary["total_paid"]) == Decimal("1000.00")
    assert Decimal(summary["outstanding"]) == Decimal("2000.00")


# ---------------------------------------------------------------------------
# Automation templates
# ---------------------------------------------------------------------------

def test_automation_templates_list():
    lib = AutomationTemplateLibrary()
    templates = lib.list_templates()
    assert len(templates) >= 5


def test_automation_template_get():
    lib = AutomationTemplateLibrary()
    t = lib.get_template("lead_nurture")
    assert t is not None
    assert t["name"] == "Lead Nurture Automation"


def test_automation_template_not_found():
    lib = AutomationTemplateLibrary()
    assert lib.get_template("nonexistent") is None


# Copyright © Devin B. Royal. All Rights Reserved.
