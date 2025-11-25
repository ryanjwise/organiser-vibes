# Organiser

A simple MVC-style TUI todo list application built with Ruby and the TTY ecosystem.

## Purpose

This project is designed to explore Claude Code features and demonstrate how to integrate them into professional workflows.

## Project Structure

```
organiser/
├── app/
│   ├── models/       # Data models and business logic
│   ├── views/        # TUI presentation layer
│   └── controllers/  # Application flow control
├── db/               # Database files and migrations
├── lib/              # Utility classes and helpers
└── main.rb           # Application entry point
```

## Requirements

- Ruby 3.3.6 (managed via asdf)
- Bundler

## Setup

```bash
# Install Ruby version
asdf install

# Install dependencies
bundle install
```

## Running

```bash
ruby main.rb
```
