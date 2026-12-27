"""
Copyright © Devin B. Royal. All Rights Reserved.

J1K-AAB-001 — AI Agency Business-in-a-Box
Core Engine: Agency setup wizard, service catalog, proposal generator,
client portal, invoice engine, and AI-automation workflow templates.

AI DISCLOSURE: AI-enhanced proposal generation requires an external LLM
provider (OpenAI, Anthropic, or Ollama) and may incur charges. All features
work offline in template mode with no external credentials required.
"""

from __future__ import annotations

import json
import re
import secrets
import time
from dataclasses import dataclass, field, asdict
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class ServiceType(str, Enum):
    AI_AUTOMATION = "ai_automation"
    CHATBOT = "chatbot"
    DATA_ANALYTICS = "data_analytics"
    CONTENT_GENERATION = "content_generation"
    WORKFLOW_INTEGRATION = "workflow_integration"
    CUSTOM = "custom"


class ProposalStatus(str, Enum):
    DRAFT = "draft"
    SENT = "sent"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    EXPIRED = "expired"


class InvoiceStatus(str, Enum):
    DRAFT = "draft"
    SENT = "sent"
    PAID = "paid"
    OVERDUE = "overdue"
    CANCELLED = "cancelled"


class ProjectStatus(str, Enum):
    DISCOVERY = "discovery"
    IN_PROGRESS = "in_progress"
    REVIEW = "review"
    COMPLETED = "completed"
    ON_HOLD = "on_hold"


# ---------------------------------------------------------------------------
# Default service catalog
# ---------------------------------------------------------------------------

DEFAULT_SERVICES: List[Dict[str, Any]] = [
    {
        "service_id": "svc_ai_chatbot",
        "name": "AI Chatbot Development",
        "type": ServiceType.CHATBOT,
        "description": "Custom AI chatbot for customer support or lead generation.",
        "base_price": "2500.00",
        "unit": "project",
        "deliverables": ["Trained chatbot", "Integration guide", "30-day support"],
    },
    {
        "service_id": "svc_automation",
        "name": "Business Process Automation",
        "type": ServiceType.AI_AUTOMATION,
        "description": "Automate repetitive workflows using AI and no-code tools.",
        "base_price": "1500.00",
        "unit": "workflow",
        "deliverables": ["Automation blueprint", "Implementation", "Training session"],
    },
    {
        "service_id": "svc_analytics",
        "name": "Data Analytics Dashboard",
        "type": ServiceType.DATA_ANALYTICS,
        "description": "Custom analytics dashboard with KPI tracking.",
        "base_price": "3000.00",
        "unit": "project",
        "deliverables": ["Dashboard", "Data pipeline", "Documentation"],
    },
    {
        "service_id": "svc_content",
        "name": "AI Content Generation Setup",
        "type": ServiceType.CONTENT_GENERATION,
        "description": "AI-powered content pipeline for blogs, social, and email.",
        "base_price": "800.00",
        "unit": "month",
        "deliverables": ["Content workflow", "Templates", "AI prompts library"],
    },
    {
        "service_id": "svc_integration",
        "name": "AI Workflow Integration",
        "type": ServiceType.WORKFLOW_INTEGRATION,
        "description": "Integrate AI capabilities into existing software stacks.",
        "base_price": "5000.00",
        "unit": "project",
        "deliverables": ["Integration architecture", "API connectors", "Testing"],
    },
]


# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------

@dataclass
class AgencyProfile:
    agency_id: str
    name: str
    owner_name: str
    email: str
    phone: str = ""
    website: str = ""
    address: str = ""
    tagline: str = ""
    specializations: List[str] = field(default_factory=list)
    created_at: int = field(default_factory=lambda: int(time.time()))

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ServiceItem:
    service_id: str
    name: str
    service_type: str
    description: str
    base_price: str    # Decimal string
    unit: str = "project"
    deliverables: List[str] = field(default_factory=list)
    is_active: bool = True

    def price(self) -> Decimal:
        return Decimal(self.base_price)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class Client:
    client_id: str
    name: str
    contact_name: str
    email: str
    phone: str = ""
    company: str = ""
    industry: str = ""
    notes: str = ""
    created_at: int = field(default_factory=lambda: int(time.time()))

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ProposalLineItem:
    service_id: str
    service_name: str
    quantity: int
    unit_price: str     # Decimal string
    description: str = ""

    def subtotal(self) -> Decimal:
        return (Decimal(self.unit_price) * self.quantity).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


@dataclass
class Proposal:
    proposal_id: str
    client_id: str
    agency_id: str
    title: str
    line_items: List[ProposalLineItem] = field(default_factory=list)
    status: str = ProposalStatus.DRAFT
    valid_days: int = 30
    notes: str = ""
    terms: str = "Net 30. 50% deposit required to begin work."
    created_at: int = field(default_factory=lambda: int(time.time()))

    def total(self) -> Decimal:
        return sum((li.subtotal() for li in self.line_items), Decimal("0.00")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

    def expires_at(self) -> int:
        return self.created_at + self.valid_days * 86400

    def to_dict(self) -> Dict[str, Any]:
        return {
            "proposal_id": self.proposal_id,
            "client_id": self.client_id,
            "agency_id": self.agency_id,
            "title": self.title,
            "status": self.status,
            "total": str(self.total()),
            "line_items": [
                {
                    "service_id": li.service_id,
                    "service_name": li.service_name,
                    "quantity": li.quantity,
                    "unit_price": li.unit_price,
                    "subtotal": str(li.subtotal()),
                }
                for li in self.line_items
            ],
            "valid_days": self.valid_days,
            "notes": self.notes,
            "terms": self.terms,
            "created_at": self.created_at,
        }


@dataclass
class Invoice:
    invoice_id: str
    client_id: str
    agency_id: str
    proposal_id: Optional[str]
    line_items: List[ProposalLineItem]
    status: str = InvoiceStatus.DRAFT
    due_days: int = 30
    notes: str = ""
    created_at: int = field(default_factory=lambda: int(time.time()))
    paid_at: Optional[int] = None

    def total(self) -> Decimal:
        return sum((li.subtotal() for li in self.line_items), Decimal("0.00")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

    def due_at(self) -> int:
        return self.created_at + self.due_days * 86400

    def to_dict(self) -> Dict[str, Any]:
        return {
            "invoice_id": self.invoice_id,
            "client_id": self.client_id,
            "total": str(self.total()),
            "status": self.status,
            "due_days": self.due_days,
            "created_at": self.created_at,
            "paid_at": self.paid_at,
        }


@dataclass
class Project:
    project_id: str
    client_id: str
    agency_id: str
    name: str
    proposal_id: Optional[str] = None
    status: str = ProjectStatus.DISCOVERY
    deliverables: List[str] = field(default_factory=list)
    milestones: List[Dict[str, Any]] = field(default_factory=list)
    notes: str = ""
    created_at: int = field(default_factory=lambda: int(time.time()))

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ---------------------------------------------------------------------------
# In-memory store
# ---------------------------------------------------------------------------

class AgencyStore:
    def __init__(self) -> None:
        self._profile: Optional[AgencyProfile] = None
        self._services: Dict[str, ServiceItem] = {}
        self._clients: Dict[str, Client] = {}
        self._proposals: Dict[str, Proposal] = {}
        self._invoices: Dict[str, Invoice] = {}
        self._projects: Dict[str, Project] = {}

    # Profile ---------------------------------------------------------------
    def set_profile(self, profile: AgencyProfile) -> None:
        self._profile = profile

    def get_profile(self) -> Optional[AgencyProfile]:
        return self._profile

    # Services --------------------------------------------------------------
    def add_service(self, svc: ServiceItem) -> None:
        self._services[svc.service_id] = svc

    def get_service(self, service_id: str) -> Optional[ServiceItem]:
        return self._services.get(service_id)

    def list_services(self, active_only: bool = True) -> List[ServiceItem]:
        return [s for s in self._services.values() if not active_only or s.is_active]

    # Clients ---------------------------------------------------------------
    def add_client(self, client: Client) -> None:
        self._clients[client.client_id] = client

    def get_client(self, client_id: str) -> Optional[Client]:
        return self._clients.get(client_id)

    def list_clients(self) -> List[Client]:
        return list(self._clients.values())

    def update_client(self, client: Client) -> None:
        self._clients[client.client_id] = client

    # Proposals -------------------------------------------------------------
    def add_proposal(self, proposal: Proposal) -> None:
        self._proposals[proposal.proposal_id] = proposal

    def get_proposal(self, proposal_id: str) -> Optional[Proposal]:
        return self._proposals.get(proposal_id)

    def proposals_for_client(self, client_id: str) -> List[Proposal]:
        return [p for p in self._proposals.values() if p.client_id == client_id]

    def update_proposal(self, proposal: Proposal) -> None:
        self._proposals[proposal.proposal_id] = proposal

    # Invoices --------------------------------------------------------------
    def add_invoice(self, invoice: Invoice) -> None:
        self._invoices[invoice.invoice_id] = invoice

    def get_invoice(self, invoice_id: str) -> Optional[Invoice]:
        return self._invoices.get(invoice_id)

    def invoices_for_client(self, client_id: str) -> List[Invoice]:
        return [i for i in self._invoices.values() if i.client_id == client_id]

    def update_invoice(self, invoice: Invoice) -> None:
        self._invoices[invoice.invoice_id] = invoice

    # Projects --------------------------------------------------------------
    def add_project(self, project: Project) -> None:
        self._projects[project.project_id] = project

    def get_project(self, project_id: str) -> Optional[Project]:
        return self._projects.get(project_id)

    def projects_for_client(self, client_id: str) -> List[Project]:
        return [p for p in self._projects.values() if p.client_id == client_id]

    def update_project(self, project: Project) -> None:
        self._projects[project.project_id] = project


# ---------------------------------------------------------------------------
# ID helpers
# ---------------------------------------------------------------------------

def _new_id(prefix: str = "") -> str:
    return f"{prefix}{secrets.token_hex(8)}"


# ---------------------------------------------------------------------------
# Agency Engine
# ---------------------------------------------------------------------------

class AgencyEngine:
    """
    Core AI Agency business engine.

    Provides: agency setup, service catalog management, client CRM,
    proposal generation, invoicing, and project tracking.
    """

    def __init__(self, store: Optional[AgencyStore] = None) -> None:
        self.store = store or AgencyStore()
        self._load_default_services()

    def _load_default_services(self) -> None:
        for svc_dict in DEFAULT_SERVICES:
            svc = ServiceItem(
                service_id=svc_dict["service_id"],
                name=svc_dict["name"],
                service_type=svc_dict["type"],
                description=svc_dict["description"],
                base_price=svc_dict["base_price"],
                unit=svc_dict.get("unit", "project"),
                deliverables=svc_dict.get("deliverables", []),
            )
            self.store.add_service(svc)

    # Agency profile --------------------------------------------------------

    def setup_agency(
        self,
        name: str,
        owner_name: str,
        email: str,
        phone: str = "",
        website: str = "",
        address: str = "",
        tagline: str = "",
        specializations: Optional[List[str]] = None,
    ) -> AgencyProfile:
        email = email.strip().lower()
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
            raise ValueError(f"Invalid email: {email}")
        profile = AgencyProfile(
            agency_id=_new_id("agency_"),
            name=name.strip(),
            owner_name=owner_name.strip(),
            email=email,
            phone=phone,
            website=website,
            address=address,
            tagline=tagline,
            specializations=specializations or [],
        )
        self.store.set_profile(profile)
        return profile

    def get_agency_profile(self) -> Optional[AgencyProfile]:
        return self.store.get_profile()

    # Service catalog -------------------------------------------------------

    def add_service(
        self,
        name: str,
        service_type: str,
        description: str,
        base_price: str,
        unit: str = "project",
        deliverables: Optional[List[str]] = None,
    ) -> ServiceItem:
        price = Decimal(base_price)
        if price < 0:
            raise ValueError("Service price cannot be negative")
        svc = ServiceItem(
            service_id=_new_id("svc_"),
            name=name.strip(),
            service_type=service_type,
            description=description.strip(),
            base_price=str(price.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
            unit=unit,
            deliverables=deliverables or [],
        )
        self.store.add_service(svc)
        return svc

    def list_services(self) -> List[ServiceItem]:
        return self.store.list_services(active_only=True)

    # Client management -----------------------------------------------------

    def add_client(
        self,
        name: str,
        contact_name: str,
        email: str,
        phone: str = "",
        company: str = "",
        industry: str = "",
        notes: str = "",
    ) -> Client:
        email = email.strip().lower()
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
            raise ValueError(f"Invalid email: {email}")
        client = Client(
            client_id=_new_id("client_"),
            name=name.strip(),
            contact_name=contact_name.strip(),
            email=email,
            phone=phone,
            company=company,
            industry=industry,
            notes=notes,
        )
        self.store.add_client(client)
        return client

    def get_client(self, client_id: str) -> Optional[Client]:
        return self.store.get_client(client_id)

    def list_clients(self) -> List[Client]:
        return self.store.list_clients()

    # Proposal generation ---------------------------------------------------

    def create_proposal(
        self,
        client_id: str,
        title: str,
        line_items: List[Dict[str, Any]],
        notes: str = "",
        valid_days: int = 30,
    ) -> Proposal:
        client = self.store.get_client(client_id)
        if not client:
            raise ValueError(f"Client not found: {client_id}")
        profile = self.store.get_profile()
        agency_id = profile.agency_id if profile else "unset"

        parsed_items: List[ProposalLineItem] = []
        for item in line_items:
            parsed_items.append(ProposalLineItem(
                service_id=item.get("service_id", ""),
                service_name=item.get("service_name", ""),
                quantity=int(item.get("quantity", 1)),
                unit_price=str(Decimal(item["unit_price"]).quantize(Decimal("0.01"))),
                description=item.get("description", ""),
            ))

        proposal = Proposal(
            proposal_id=_new_id("prop_"),
            client_id=client_id,
            agency_id=agency_id,
            title=title.strip(),
            line_items=parsed_items,
            notes=notes,
            valid_days=valid_days,
        )
        self.store.add_proposal(proposal)
        return proposal

    def update_proposal_status(self, proposal_id: str, status: str) -> Proposal:
        proposal = self.store.get_proposal(proposal_id)
        if not proposal:
            raise ValueError(f"Proposal not found: {proposal_id}")
        if status not in [s.value for s in ProposalStatus]:
            raise ValueError(f"Invalid status: {status}")
        proposal.status = status
        self.store.update_proposal(proposal)
        return proposal

    def generate_proposal_text(self, proposal_id: str) -> str:
        """Generate a text proposal document (offline mode — no AI required)."""
        proposal = self.store.get_proposal(proposal_id)
        if not proposal:
            raise ValueError(f"Proposal not found: {proposal_id}")
        client = self.store.get_client(proposal.client_id)
        profile = self.store.get_profile()

        agency_name = profile.name if profile else "AI Agency"
        client_name = client.name if client else "Valued Client"

        lines = [
            f"PROPOSAL: {proposal.title}",
            f"Prepared for: {client_name}",
            f"Prepared by: {agency_name}",
            f"Valid for: {proposal.valid_days} days",
            "",
            "SERVICES",
            "-" * 40,
        ]
        for li in proposal.line_items:
            lines.append(f"  {li.service_name} (x{li.quantity}) — ${li.subtotal()}")
        lines += [
            "-" * 40,
            f"  TOTAL: ${proposal.total()}",
            "",
            f"Terms: {proposal.terms}",
            f"Notes: {proposal.notes}" if proposal.notes else "",
            "",
            "Copyright © Devin B. Royal. All Rights Reserved.",
        ]
        return "\n".join(lines)

    # Invoice engine --------------------------------------------------------

    def create_invoice_from_proposal(self, proposal_id: str, due_days: int = 30) -> Invoice:
        proposal = self.store.get_proposal(proposal_id)
        if not proposal:
            raise ValueError(f"Proposal not found: {proposal_id}")
        profile = self.store.get_profile()
        agency_id = profile.agency_id if profile else "unset"

        invoice = Invoice(
            invoice_id=_new_id("inv_"),
            client_id=proposal.client_id,
            agency_id=agency_id,
            proposal_id=proposal_id,
            line_items=proposal.line_items,
            due_days=due_days,
        )
        self.store.add_invoice(invoice)
        return invoice

    def mark_invoice_paid(self, invoice_id: str) -> Invoice:
        invoice = self.store.get_invoice(invoice_id)
        if not invoice:
            raise ValueError(f"Invoice not found: {invoice_id}")
        invoice.status = InvoiceStatus.PAID
        invoice.paid_at = int(time.time())
        self.store.update_invoice(invoice)
        return invoice

    # Project management ----------------------------------------------------

    def create_project(
        self,
        client_id: str,
        name: str,
        proposal_id: Optional[str] = None,
        deliverables: Optional[List[str]] = None,
    ) -> Project:
        client = self.store.get_client(client_id)
        if not client:
            raise ValueError(f"Client not found: {client_id}")
        profile = self.store.get_profile()
        agency_id = profile.agency_id if profile else "unset"
        project = Project(
            project_id=_new_id("proj_"),
            client_id=client_id,
            agency_id=agency_id,
            name=name.strip(),
            proposal_id=proposal_id,
            deliverables=deliverables or [],
        )
        self.store.add_project(project)
        return project

    def advance_project(self, project_id: str) -> Project:
        """Move project to next status stage."""
        project = self.store.get_project(project_id)
        if not project:
            raise ValueError(f"Project not found: {project_id}")
        order = [
            ProjectStatus.DISCOVERY,
            ProjectStatus.IN_PROGRESS,
            ProjectStatus.REVIEW,
            ProjectStatus.COMPLETED,
        ]
        try:
            idx = order.index(project.status)
            if idx < len(order) - 1:
                project.status = order[idx + 1]
        except ValueError:
            pass
        self.store.update_project(project)
        return project

    # Analytics & reporting -------------------------------------------------

    def revenue_summary(self) -> Dict[str, Any]:
        """Calculate total invoiced and paid revenue (Decimal arithmetic)."""
        total_invoiced = Decimal("0.00")
        total_paid = Decimal("0.00")
        for inv in self.store._invoices.values():
            total_invoiced += inv.total()
            if inv.status == InvoiceStatus.PAID:
                total_paid += inv.total()
        return {
            "total_invoiced": str(total_invoiced.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
            "total_paid": str(total_paid.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
            "outstanding": str(
                (total_invoiced - total_paid).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            ),
            "invoice_count": len(self.store._invoices),
            "client_count": len(self.store._clients),
        }

    def proposal_pipeline(self) -> Dict[str, Any]:
        """Proposal pipeline by status."""
        counts: Dict[str, int] = {}
        total_value: Dict[str, str] = {}
        for prop in self.store._proposals.values():
            counts[prop.status] = counts.get(prop.status, 0) + 1
        return {"by_status": counts, "total_proposals": len(self.store._proposals)}


# ---------------------------------------------------------------------------
# Automation Workflow Templates
# ---------------------------------------------------------------------------

AUTOMATION_TEMPLATES: List[Dict[str, str]] = [
    {
        "id": "lead_nurture",
        "name": "Lead Nurture Automation",
        "description": "Automatically follow up with new leads via email sequence.",
        "tools": "CRM + Email provider + AI copywriting",
    },
    {
        "id": "proposal_to_invoice",
        "name": "Proposal-to-Invoice Pipeline",
        "description": "Auto-generate invoice when proposal is marked accepted.",
        "tools": "Agency CRM + Invoice engine",
    },
    {
        "id": "content_repurpose",
        "name": "Content Repurposing Pipeline",
        "description": "Take one piece of content and distribute to 5 channels.",
        "tools": "AI content generation + Social scheduler",
    },
    {
        "id": "client_onboarding",
        "name": "Client Onboarding Sequence",
        "description": "Welcome email, questionnaire, and kickoff scheduling.",
        "tools": "Email + Calendar + Client portal",
    },
    {
        "id": "reporting_automation",
        "name": "Monthly Reporting Automation",
        "description": "Auto-generate and send monthly client reports.",
        "tools": "Analytics + PDF generator + Email",
    },
]


class AutomationTemplateLibrary:
    """Read-only catalog of AI agency automation workflow templates."""

    def list_templates(self) -> List[Dict[str, str]]:
        return AUTOMATION_TEMPLATES

    def get_template(self, template_id: str) -> Optional[Dict[str, str]]:
        for t in AUTOMATION_TEMPLATES:
            if t["id"] == template_id:
                return t
        return None


# Copyright © Devin B. Royal. All Rights Reserved.
