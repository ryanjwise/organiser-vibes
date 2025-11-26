# frozen_string_literal: true

require 'sqlite3'

# Database schema setup
module Database
  DB_PATH = File.join(__dir__, 'organiser.db')

  def self.setup
    db = SQLite3::Database.new(DB_PATH)

    # Create todos table
    db.execute <<-SQL
      CREATE TABLE IF NOT EXISTS todos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        description TEXT,
        status TEXT DEFAULT 'pending',
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        completed_at DATETIME DEFAULT NULL
      );
    SQL

    db.close

    # Run migrations
    require_relative 'migrations/001_add_completed_at'
    Migrations.add_completed_at
  end

  def self.connection
    SQLite3::Database.new(DB_PATH).tap do |db|
      db.results_as_hash = true
    end
  end

  def self.with_connection
    db = connection
    begin
      yield db
    ensure
      db.close
    end
  end
end
