# frozen_string_literal: true

require_relative '../../db/schema'

# Todo model for managing todo items
class Todo
  STATUS_PENDING = 'pending'
  STATUS_IN_PROGRESS = 'in_progress'
  STATUS_COMPLETED = 'completed'
  VALID_STATUSES = [STATUS_PENDING, STATUS_IN_PROGRESS, STATUS_COMPLETED].freeze

  attr_reader :id, :title, :description, :status, :created_at, :updated_at, :completed_at

  def initialize(attributes = {})
    @id = attributes['id']
    @title = attributes['title']
    @description = attributes['description']
    @status = attributes['status'] || 'pending'
    @created_at = attributes['created_at']
    @updated_at = attributes['updated_at']
    @completed_at = attributes['completed_at']
  end

  # Create a new todo
  def self.create(title:, description: nil, status: 'pending')
    return nil unless VALID_STATUSES.include?(status)

    id = Database.with_connection do |db|
      if status == STATUS_COMPLETED
        db.execute(
          'INSERT INTO todos (title, description, status, completed_at) VALUES (?, ?, ?, CURRENT_TIMESTAMP)',
          [title, description, status]
        )
      else
        db.execute(
          'INSERT INTO todos (title, description, status) VALUES (?, ?, ?)',
          [title, description, status]
        )
      end
      db.last_insert_row_id
    end

    find(id)
  end

  # Find all todos
  def self.all
    rows = Database.with_connection do |db|
      db.execute('SELECT * FROM todos ORDER BY created_at DESC, id DESC')
    end

    rows.map { |row| new(row) }
  end

  # Find a todo by id
  def self.find(id)
    row = Database.with_connection do |db|
      db.execute('SELECT * FROM todos WHERE id = ?', [id]).first
    end

    row ? new(row) : nil
  end

  # Combined search, filter, and sort
  # @param search [String] keyword to search in ID, title, description
  # @param status [String] status filter (all, pending, in_progress, completed)
  # @param sort [Symbol] sort option (:smart, :newest, :oldest, :updated, :alpha)
  # @return [Array<Todo>] matching todos sorted by preference
  def self.query(search: nil, status: nil, sort: :smart)
    # First check for exact ID match if search looks like a number
    if search && search.strip.match?(/^\d+$/)
      exact_match = find(search.strip.to_i)
      if exact_match
        # Apply status filter if needed
        if status && status != 'all' && VALID_STATUSES.include?(status)
          return exact_match.status == status ? [exact_match] : []
        else
          return [exact_match]
        end
      end
    end

    sql = 'SELECT * FROM todos WHERE 1=1'
    params = []

    # Build WHERE clause for search in title and description
    if search && !search.strip.empty?
      sql += ' AND (title LIKE ? OR COALESCE(description, "") LIKE ?)'
      params << "%#{search}%"
      params << "%#{search}%"
    end

    # Build WHERE clause for status filter
    if status && status != 'all' && VALID_STATUSES.include?(status)
      sql += ' AND status = ?'
      params << status
    end

    # Add ORDER BY clause based on sort option
    sql += case sort
           when :smart
             # in_progress (by updated_at), then pending (by created_at), then completed (by completed_at)
             " ORDER BY
               CASE status
                 WHEN '#{STATUS_IN_PROGRESS}' THEN 1
                 WHEN '#{STATUS_PENDING}' THEN 2
                 WHEN '#{STATUS_COMPLETED}' THEN 3
               END,
               CASE status
                 WHEN '#{STATUS_IN_PROGRESS}' THEN updated_at
                 WHEN '#{STATUS_PENDING}' THEN created_at
                 WHEN '#{STATUS_COMPLETED}' THEN COALESCE(completed_at, updated_at)
               END DESC"
           when :newest
             ' ORDER BY created_at DESC, id DESC'
           when :oldest
             ' ORDER BY created_at ASC, id ASC'
           when :updated
             ' ORDER BY updated_at DESC, id DESC'
           when :alpha
             ' ORDER BY title ASC, id ASC'
           else
             ' ORDER BY created_at DESC, id DESC'
           end

    rows = Database.with_connection do |db|
      db.execute(sql, params)
    end

    rows.map { |row| new(row) }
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

      # Handle completed_at timestamp
      if attributes[:status] == STATUS_COMPLETED && @status != STATUS_COMPLETED
        # Status changed to completed
        updates << 'completed_at = CURRENT_TIMESTAMP'
      elsif attributes[:status] != STATUS_COMPLETED && @status == STATUS_COMPLETED
        # Status changed from completed to something else
        updates << 'completed_at = NULL'
      end
    end

    return false if updates.empty?

    updates << 'updated_at = CURRENT_TIMESTAMP'
    values << @id

    Database.with_connection do |db|
      db.execute(
        "UPDATE todos SET #{updates.join(', ')} WHERE id = ?",
        values
      )
    end

    reload
  end

  # Delete a todo
  def destroy
    Database.with_connection do |db|
      db.execute('DELETE FROM todos WHERE id = ?', [@id])
    end

    true
  end

  # Delete a todo by id
  def self.destroy(id)
    todo = find(id)
    todo&.destroy
  end

  # Seed the database with dummy todos
  def self.seed(count = 10)
    require 'faker'

    count = [[count, 1].max, 100].min # Ensure count is between 1 and 100

    statuses = VALID_STATUSES
    created = []

    count.times do
      # Use various Faker methods to generate realistic todo items
      title = case rand(6)
              when 0
                "#{Faker::Verb.past_participle.capitalize} #{Faker::Company.buzzword}"
              when 1
                "#{Faker::Hacker.verb.capitalize} #{Faker::Hacker.noun}"
              when 2
                "#{Faker::Verb.base.capitalize} #{Faker::Marketing.buzzwords}"
              when 3
                Faker::Company.bs.capitalize
              when 4
                "#{Faker::Verb.base.capitalize} the #{Faker::Adjective.positive} #{Faker::Hacker.noun}"
              else
                Faker::Hacker.say_something_smart.split('.').first
              end

      # 70% chance of having a description
      description = if rand < 0.7
                      case rand(5)
                      when 0
                        Faker::Quote.yoda
                      when 1
                        Faker::Hacker.say_something_smart
                      when 2
                        Faker::Marketing.buzzwords
                      when 3
                        Faker::ChuckNorris.fact
                      else
                        Faker::Lorem.sentence(word_count: rand(5..15))
                      end
                    end

      status = statuses.sample

      todo = create(title: title, description: description, status: status)
      created << todo if todo
    end

    created
  end

  private

  def reload
    updated = self.class.find(@id)
    return false unless updated

    @title = updated.title
    @description = updated.description
    @status = updated.status
    @updated_at = updated.updated_at
    @completed_at = updated.completed_at

    true
  end
end
