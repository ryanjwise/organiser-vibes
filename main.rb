#!/usr/bin/env ruby
# frozen_string_literal: true

# Entry point for the Organiser application

require_relative 'app/controllers/todo_controller'

begin
  controller = TodoController.new
  controller.run
rescue Interrupt
  puts "\n\nExiting gracefully..."
  exit 0
rescue StandardError => e
  puts "\nAn error occurred: #{e.message}"
  puts e.backtrace.join("\n")
  exit 1
end
