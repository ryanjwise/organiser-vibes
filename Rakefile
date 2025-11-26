# frozen_string_literal: true

require 'rake'
require_relative 'app/models/todo'

namespace :db do
  desc 'Seed the database with dummy todo items (default: 10, max: 100)'
  task :seed_todos, [:count] do |_t, args|
    count = (args[:count] || 10).to_i

    puts "Seeding database with #{count} todo items..."
    todos = Todo.seed(count)

    status_counts = todos.group_by(&:status).transform_values(&:count)

    puts "\nSuccessfully created #{todos.count} todos:"
    status_counts.each { |status, count| puts "  #{status}: #{count}" }

    puts "\nSample todos:"
    todos.first([5, todos.count].min).each do |todo|
      desc_preview = todo.description ? " - #{todo.description[0..40]}..." : ""
      puts "  - [#{todo.status}] #{todo.title}#{desc_preview}"
    end
  end
end
