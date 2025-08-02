# Discord Store Bot

## Overview

This is a comprehensive Discord store bot designed to manage an online store directly through Discord channels. The bot provides a complete e-commerce solution with interactive ticket-based customer service, automated product management, multiple payment processing options, points/loyalty system, and comprehensive sales tracking. Built with Discord.py framework and SQLite for data persistence, supporting both modern slash commands and traditional prefix commands for different user interactions.

## Current Status (Updated August 1, 2025)

✅ **COMPLETED FEATURES:**
- Complete bot architecture with modular design
- Database system with SQLite (users, sales, tickets, feedback, product availability)
- Interactive store interface with persistent views
- Ticket system with automated channel creation
- Product selection system (Design, Nitro, Accounts, Other)
- Payment method selection (Credit, PayPal, Bank Transfer)
- Staff commands for order management (-dn, -tax, -come, -close)
- Admin commands for bot management (-say, -embed)
- Commission system with percentage-based calculation (default 10%)
- Commission tracking and statistics (-commission command)
- Admin commission management (-setcommission command)
- Enhanced sales database with commission and net amount tracking
- Comprehensive logging system (ticket logs, sales logs)
- HTML transcript generation for closed tickets
- Points/loyalty system (1$ = 1 point, feedback rewards)
- Feedback system with automatic reposting as embeds
- Product availability management
- Arabic language interface with proper RTL support
- Separate emojis configuration file for easy customization
- **NEW: Complete privacy system for customer discretion**
- **NEW: Hidden product selections and payment methods**
- **NEW: Ephemeral messages for sensitive interactions**
- **NEW: Unified product selection interface (no separate messages)**
- **NEW: Payment confirmation system with ProBot-style invoices**
- **NEW: Ephemeral (private) product selection responses for customer privacy**
- **NEW: Discord Server Boosts system with flexible options (7/14 boosts, 1/3 months)**
- **NEW: Updated Nitro system to match Boosts flow (نيترو بيسك/قيمنق + شهر/سنة)**
- **NEW: Simplified Visa system with direct buttons (تفعيل داخل حساب/تفعيل لوحدك)**
- **NEW: Enhanced invoice system with admin logging and persistent ticket links**
- **NEW: Private invoice messages without ticket links (links only in admin logs)**
- **NEW: Slash commands for price management (/setprice and /prices for staff)**
- **NEW: Complete price management system with validation and logging**
- **NEW: Category images system - custom banners displayed when selecting product categories**
- **NEW: Visual enhancement with category-specific images for better user experience**
- **NEW: Enhanced effects system with automatic ticket renaming based on effect name and price**
- **NEW: Step-by-step effects workflow with automatic message deletion for clean tickets**
- **NEW: Sequential data collection: name → price → image with guided prompts**
- **NEW: Auto-cleanup system removing user and bot messages after each step**
- **UPDATED: Simplified effects workflow with minimal messaging (Updated August 2, 2025)**
  - When selecting "افكتات" section: Bot asks "اكتب اسم الافكت" (no extra text)
  - After entering name: Bot asks "اكتب سعر الافكت" (no extra text) 
  - After entering price: Bot asks "ارسل صورة الافكت" (no extra text)
  - After image upload: All messages deleted, ticket renamed to "effect-name-price", final embed with all details and image displayed

✅ **RUNNING AND OPERATIONAL (Last Updated: August 1, 2025):**
- ✅ Bot successfully connected to Discord Gateway and fully operational
- ✅ Discord Token integrated and working (Bot ID: 1297531770773700608)
- ✅ Database initialized and ready for transactions
- ✅ 4 slash commands successfully synced (/shop, /points, and admin commands)
- ✅ Privacy system activated (product selections now hidden)
- ✅ Commission system working with 10% default rate
- ✅ **NEW: Custom Discord emojis integrated for enhanced UI**
- ✅ **NEW: Credit transfer tax system with 5% rate and channel restrictions**
- ✅ **NEW: Unified product selection - everything stays in same message**
- ✅ **NEW: Fixed database commission_amount column issue**
- ✅ **NEW: Payment confirmation system with invoice generation**
- ✅ **NEW: ProBot-style invoice system with serial numbers (INV-2025-XXXX)**
- ✅ **NEW: Ephemeral product selections for enhanced privacy**
- ✅ All core systems functioning properly with custom branding

## User Preferences

Preferred communication style: Simple, everyday language.

### Tax System Requirements (Updated July 31, 2025):
- **NEW SYSTEM**: User enters original amount, system adds tax
- "tax 10k" command shows "**10527**" - adds 5.27% tax to original amount
- User input: original amount → System output: amount + tax
- Example: tax 10k → 10000 + 527 tax = 10527 total
- Numbers displayed without commas (e.g., "10527" not "10,527")
- Channel restrictions: Commands work in:
  - Ticket channels (starting with "ticket-")
  - Admin-approved channels  
  - Any channel for users with Administration/Administrator/Admin roles
- Supports all formats: k, m, b, مليار, billion

## System Architecture

The bot follows a modular architecture with clear separation of concerns:

- **Main Application**: `main.py` serves as the entry point and bot initialization
- **Modular Components**: Organized into separate modules for commands, views, utilities, and data management
- **Event-Driven**: Built on Discord.py's event-driven architecture using commands and views
- **Database Layer**: SQLite-based data persistence with async operations
- **Configuration Management**: JSON-based configuration system for flexible setup

## Key Components

### Core Bot (`main.py`)
- **DiscordStoreBot**: Main bot class extending discord.py's commands.Bot
- **Initialization**: Sets up intents, database, and loads all components
- **Persistent Views**: Maintains UI components across bot restarts

### Database Layer (`bot/database.py`)
- **SQLite Backend**: Uses SQLite for data persistence
- **Async Operations**: Thread-safe database operations with asyncio locks
- **Key Tables**: Users (points/stats), Sales (transaction records), Tickets (support tracking)
- **Data Management**: Handles user points, sales records, and ticket lifecycle

### Command System
- **Slash Commands** (`bot/commands/slash_commands.py`): Modern Discord interactions
- **Prefix Commands** (`bot/commands/prefix_commands.py`): Traditional text-based commands
- **Role-Based Access**: Staff and admin command restrictions

### User Interface (`bot/views/store_views.py`)
- **Interactive Views**: Discord UI components for store interaction
- **StoreView**: Main store interface with ticket creation
- **ProductSelectionView**: Product browsing and selection interface
- **Persistent Views**: UI components that survive bot restarts

### Utilities
- **Permissions** (`bot/utils/permissions.py`): Role-based access control
- **Logging** (`bot/utils/logging_utils.py`): Comprehensive logging system
- **Transcripts** (`bot/utils/transcript.py`): HTML transcript generation for tickets

### Configuration (`bot/config.py`)
- **JSON-Based**: Flexible configuration management
- **Product Catalog**: Hierarchical product structure with categories and subcategories
- **Payment Methods**: Multiple payment option configurations
- **Channel Management**: Discord channel and role ID management

## Data Flow

1. **Customer Interaction**: Users interact with the store through Discord UI components
2. **Ticket Creation**: Customers open support tickets for purchases
3. **Staff Processing**: Staff members handle tickets using prefix commands
4. **Transaction Recording**: All sales are logged to the database
5. **Points System**: Customers earn points based on purchases
6. **Logging**: All activities are logged for audit trails

## External Dependencies

### Discord.py Framework
- **Purpose**: Core Discord bot functionality
- **Rationale**: Official Discord API wrapper with comprehensive features
- **Features Used**: Commands, Views, Intents, Permissions

### SQLite Database
- **Purpose**: Local data persistence
- **Rationale**: Lightweight, serverless database perfect for bot data
- **Use Cases**: User data, sales records, ticket tracking

### JSON Configuration
- **Purpose**: External configuration management
- **Rationale**: Human-readable, easily editable configuration format
- **Contains**: Product catalog, payment methods, channel IDs, role IDs

## Deployment Strategy

### Development Setup
- **Local Development**: Direct Python execution with local SQLite database
- **Configuration**: JSON file-based configuration management
- **Logging**: File and console logging for debugging

### Production Considerations
- **Database**: SQLite is suitable for small to medium deployments
- **Scaling**: For larger deployments, consider migrating to PostgreSQL
- **Environment Variables**: Bot token should be stored securely
- **Persistence**: Database and configuration files need persistent storage

### Key Features
- **Multi-language Support**: Primarily Arabic interface with English fallbacks
- **Payment Integration**: Multiple payment method support (Credit, PayPal, Bank Transfer)
- **Audit Trail**: Comprehensive logging and transcript generation
- **User Management**: Points system and purchase tracking
- **Staff Tools**: Administrative commands for order processing
- **Ticket System**: Structured customer support workflow

The architecture prioritizes modularity, maintainability, and user experience while providing a complete e-commerce solution within Discord's ecosystem.