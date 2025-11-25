# frozen_string_literal: true

require_relative '../../db/schema'

# Todo model for managing todo items
class Todo
  VALID_STATUSES = %w[pending in_progress completed].freeze

  attr_reader :id, :title, :description, :status, :created_at, :updated_at

  def initialize(attributes = {})
    @id = attributes['id']
    @title = attributes['title']
    @description = attributes['description']
    @status = attributes['status'] || 'pending'
    @created_at = attributes['created_at']
    @updated_at = attributes['updated_at']
  end

  # Create a new todo
  def self.create(title:, description: nil, status: 'pending')
    return nil unless VALID_STATUSES.include?(status)

    db = Database.connection
    db.execute(
      'INSERT INTO todos (title, description, status) VALUES (?, ?, ?)',
      [title, description, status]
    )
    id = db.last_insert_row_id
    db.close

    find(id)
  end

  # Find all todos
  def self.all
    db = Database.connection
    rows = db.execute('SELECT * FROM todos ORDER BY created_at DESC, id DESC')
    db.close

    rows.map { |row| new(row) }
  end

  # Find a todo by id
  def self.find(id)
    db = Database.connection
    row = db.execute('SELECT * FROM todos WHERE id = ?', [id]).first
    db.close

    row ? new(row) : nil
  end

  # Update a todo
  def update(attributes = {})
    updates = []
    values = []

    if attributes[:title]
      updates << 'title = ?'
      values << attributes[:title]
    end

    if attributes[:description]
      updates << 'description = ?'
      values << attributes[:description]
    end

    if attributes[:status] && VALID_STATUSES.include?(attributes[:status])
      updates << 'status = ?'
      values << attributes[:status]
    end

    return false if updates.empty?

    updates << 'updated_at = CURRENT_TIMESTAMP'
    values << @id

    db = Database.connection
    db.execute(
      "UPDATE todos SET #{updates.join(', ')} WHERE id = ?",
      values
    )
    db.close

    reload
  end

  # Delete a todo
  def destroy
    db = Database.connection
    db.execute('DELETE FROM todos WHERE id = ?', [@id])
    db.close

    true
  end

  # Delete a todo by id
  def self.destroy(id)
    todo = find(id)
    todo&.destroy
  end

  private

  def reload
    updated = self.class.find(@id)
    return false unless updated

    @title = updated.title
    @description = updated.description
    @status = updated.status
    @updated_at = updated.updated_at

    true
  end
end
