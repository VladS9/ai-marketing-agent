from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database.connection import Base


class Client(Base):
    __tablename__ = "clients"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    business_type = Column(String(50), nullable=False)
    whatsapp_number = Column(String(20))
    subscription_price = Column(Integer)
    created_at = Column(DateTime, server_default=func.now())

    leads = relationship("Lead", back_populates="client")
    properties = relationship("Property", back_populates="client")
    campaigns = relationship("Campaign", back_populates="client")


class Property(Base):
    __tablename__ = "properties"

    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"))

    # Date proprietate
    title = Column(String(255))
    property_type = Column(String(50))   # apartament, casa, garsoniera, teren
    rooms = Column(Integer)
    sqm = Column(Integer)
    price = Column(Integer)              # EUR
    location = Column(String(255))
    description = Column(Text)
    images = Column(Text)                # JSON list cu URL-uri poze

    # Sursă
    source = Column(String(50), default="manual")  # manual, imobiliare.ro, olx
    source_url = Column(String(500))

    # Status
    status = Column(String(20), default="active")  # active, paused, sold
    campaign_active = Column(Boolean, default=True)

    # Statistici
    leads_found = Column(Integer, default=0)
    messages_sent = Column(Integer, default=0)
    responses_received = Column(Integer, default=0)
    interested_leads = Column(Integer, default=0)

    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())

    client = relationship("Client", back_populates="properties")
    campaigns = relationship("Campaign", back_populates="property")


class Campaign(Base):
    __tablename__ = "campaigns"

    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"))
    property_id = Column(Integer, ForeignKey("properties.id"))

    # Status campanie
    status = Column(String(20), default="running")  # running, paused, completed
    campaign_type = Column(String(50), default="sale")  # sale, rental

    # Statistici
    leads_found = Column(Integer, default=0)
    messages_sent = Column(Integer, default=0)
    whatsapp_sent = Column(Integer, default=0)
    fb_comments_posted = Column(Integer, default=0)
    responses_received = Column(Integer, default=0)
    interested_leads = Column(Integer, default=0)

    started_at = Column(DateTime, server_default=func.now())
    completed_at = Column(DateTime)
    last_run_at = Column(DateTime)

    client = relationship("Client", back_populates="campaigns")
    property = relationship("Property", back_populates="campaigns")
    leads = relationship("CampaignLead", back_populates="campaign")


class CampaignLead(Base):
    __tablename__ = "campaign_leads"

    id = Column(Integer, primary_key=True, index=True)
    campaign_id = Column(Integer, ForeignKey("campaigns.id"))
    lead_id = Column(Integer, ForeignKey("leads.id"))

    # Status în această campanie
    status = Column(String(20), default="new")  # new, contacted, interested, rejected
    contact_method = Column(String(20))          # whatsapp, facebook_comment, facebook_dm

    # Mesaje
    message_sent = Column(Text)
    fb_comment = Column(Text)
    response_received = Column(Text)

    # Follow-up
    follow_up_count = Column(Integer, default=0)
    last_contact_at = Column(DateTime)
    next_follow_up_at = Column(DateTime)

    created_at = Column(DateTime, server_default=func.now())

    campaign = relationship("Campaign", back_populates="leads")
    lead = relationship("Lead", back_populates="campaign_leads")


class Lead(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"))
    name = Column(String(255))
    phone = Column(String(20))
    source = Column(String(50))
    source_url = Column(String(500))
    what_they_want = Column(Text)
    budget = Column(Integer)
    location = Column(String(255))
    score = Column(Integer, default=0)
    status = Column(String(20), default="new")  # new, contacted, interested, rejected, converted
    lead_type = Column(String(20), default="buyer")  # buyer, renter
    created_at = Column(DateTime, server_default=func.now())

    client = relationship("Client", back_populates="leads")
    messages = relationship("Message", back_populates="lead")
    responses = relationship("Response", back_populates="lead")
    campaign_leads = relationship("CampaignLead", back_populates="lead")


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    lead_id = Column(Integer, ForeignKey("leads.id"))
    message_text = Column(Text)
    message_type = Column(String(20), default="whatsapp")  # whatsapp, facebook_comment, facebook_dm
    sent_at = Column(DateTime, server_default=func.now())
    delivered = Column(Boolean, default=False)
    read = Column(Boolean, default=False)
    attempt_number = Column(Integer, default=1)

    lead = relationship("Lead", back_populates="messages")


class Response(Base):
    __tablename__ = "responses"

    id = Column(Integer, primary_key=True, index=True)
    lead_id = Column(Integer, ForeignKey("leads.id"))
    response_text = Column(Text)
    received_at = Column(DateTime, server_default=func.now())
    intent = Column(String(50))          # interested, not_interested, question, maybe
    sentiment = Column(String(20))       # positive, negative, neutral
    handled = Column(Boolean, default=False)
    auto_reply_sent = Column(Boolean, default=False)

    lead = relationship("Lead", back_populates="responses")


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"))
    lead_id = Column(Integer, ForeignKey("leads.id"), nullable=True)
    campaign_id = Column(Integer, ForeignKey("campaigns.id"), nullable=True)

    type = Column(String(50))            # hot_lead, response, campaign_complete
    title = Column(String(255))
    message = Column(Text)
    read = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())