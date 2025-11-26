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

    id = Database.with_connection do |db|
      db.execute(
        'INSERT INTO todos (title, description, status) VALUES (?, ?, ?)',
        [title, description, status]
      )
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

    true
  end
end
