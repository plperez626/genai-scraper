"""
Database models for the GenAI website scraper and manager.

This module defines the SQLAlchemy ORM models for the application's database schema.
It includes two main models:
1. GenAIWebsite: Represents scraped GenAI websites and their attributes.
2. Whitelist: Represents whitelisted domains and their status.

These models are used to create the corresponding database tables and to interact
with the database through SQLAlchemy ORM.
"""

from sqlalchemy import Column, Integer, String, Text, TIMESTAMP
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class GenAIWebsite(Base):
    """
    SQLAlchemy model representing a GenAI website.

    This model stores information about scraped GenAI websites, including
    their name, URL, description, category, and other relevant attributes.

    Attributes:
        website_id (int): Primary key, auto-incrementing integer.
        website_name (str): Name of the website (max 255 characters).
        website_url (str): URL of the website (max 300 characters), unique and required.
        website_description (str): Text description of the website.
        category (str): Category or type of the GenAI website.
        scraping_date (date): Date when the website was scraped.
        upvotes (int): Number of upvotes or popularity score, defaults to 0.
    """

    __tablename__ = "gen_ai_websites"

    website_id = Column(Integer, primary_key=True, autoincrement=True)
    website_name = Column(String(255))
    website_url = Column(String(300), unique=True, nullable=False)
    website_description = Column(Text)
    category = Column(Text)
    scraping_datetime = Column(TIMESTAMP)
    upvotes = Column(Integer, default=0, nullable=False)

    def __repr__(self):
        """
        String representation of the GenAIWebsite object.

        Returns:
            str: A string containing the website's ID and name.
        """
        return f"<GenAIWebsite(id={self.website_id}, name='{self.website_name}')>"

class is_blocked_by_zscaler(Base):
    """
    SQLAlchemy model tracking whether a GenAI website, previously scraped, was blocked
    or not by Zscaler, and if so when it was blocked.

    Attributes:
    """

    __tablename__ = "genai_blocked_or_not"

    website_id = Column(Integer, primary_key=True, autoincrement=True)
    website_url = Column(String(300), unique=True, nullable=False)
    scraping_datetime = Column(TIMESTAMP)
    zscaler_blocked_datetime = Column(TIMESTAMP, default=None)
    zscaler_whitelisted_datetime = Column(TIMESTAMP, default=None)
    
    # def __repr__(self):
    #     """
    #     String representation of the GenAIWebsite object.

    #     Returns:
    #         str: A string containing the website's ID and name.
    #     """
    #     return f"<GenAIWebsite(id={self.website_id}, name='{self.website_name}')>"

class Whitelist(Base):
    """
    SQLAlchemy model representing a whitelisted domain.

    This model stores information about domains that are whitelisted,
    including their status.

    Attributes:
        id (int): Primary key, auto-incrementing integer.
        domain (str): The whitelisted domain (max 300 characters), unique and required.
        status (str): Status of the whitelisted domain (max 50 characters).
    """

    __tablename__ = "whitelist"

    id = Column(Integer, primary_key=True, autoincrement=True)
    domain = Column(String(300), unique=True, nullable=False)
    status = Column(String(50))

    def __repr__(self):
        """
        String representation of the Whitelist object.

        Returns:
            str: A string containing the whitelisted domain and its status.
        """
        return f"<Whitelist(domain='{self.domain}', status='{self.status}')>"