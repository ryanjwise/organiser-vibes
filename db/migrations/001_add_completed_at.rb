# frozen_string_literal: true

require_relative '../schema'

# Migration to add completed_at timestamp field
module Migrations
  def self.add_completed_at
    Database.with_connection do |db|
      # Check if column already exists
      columns = db.execute('PRAGMA table_info(todos)')
      has_completed_at = columns.any? { |col| col['name'] == 'completed_at' }

      unless has_completed_at
        db.execute('ALTER TABLE todos ADD COLUMN completed_at DATETIME DEFAULT NULL')

        # Backfill completed_at for existing completed todos
        db.execute(
          "UPDATE todos SET completed_at = updated_at WHERE status = 'completed' AND completed_at IS NULL"
        )
      end
    end
  end
end
