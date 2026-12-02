# Event Ticketing Platform
Overview

The purpose of this project is to develop an online event ticketing platform that allows users to browse events, purchase tickets, view previous orders, submit reviews, and discover trending events.

The platform uses multiple databases to support transactional reliability, flexible data storage, and efficient data retrieval.

Technologies

Python

FastAPI

PostgreSQL

MongoDB

Redis

Docker

# Architecture

The system follows a three-layer architecture consisting of the client, application, and data layers.

PostgreSQL is responsible for structured and transactional data, MongoDB stores flexible event content, and Redis provides caching and popularity rankings. FastAPI connects the three databases through a REST API.

# Planned Functionality

Users

Create accounts

Browse events

View event details

Purchase tickets

View order history

Submit reviews

View trending events

Administrators

Create and manage events

Manage ticket inventory

Monitor ticket sales

Analyze event activity
#
