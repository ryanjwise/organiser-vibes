# frozen_string_literal: true

require 'time'
require 'tty-prompt'
require 'tty-table'
require 'tty-box'
require 'pastel'

# View layer for Todo TUI
class TodoView
  def initialize
    @prompt = TTY::Prompt.new
    @pastel = Pastel.new
  end

  def show_header
    box = TTY::Box.frame(
      width: 60,
      height: 5,
      align: :center,
      padding: 1,
      title: { top_left: ' Organiser ' }
    ) do
      "#{@pastel.cyan.bold('Personal TODO List')}\n" \
      "Manage your tasks efficiently"
    end

    puts "\n#{box}\n"
  end

  def show_main_menu
    @prompt.select('What would you like to do?', cycle: true) do |menu|
      menu.choice 'List all todos', :list
      menu.choice 'Create new todo', :create
      menu.choice 'Update todo', :update
      menu.choice 'Delete todo', :delete
      menu.choice 'Exit', :exit
    end
  end

  def show_todos(todos)
    if todos.empty?
      puts @pastel.yellow("\nNo todos found. Create one to get started!\n")
      return
    end

    puts @pastel.bold("\n📋 Your Todos:\n")

    rows = todos.map do |todo|
      status_color = case todo.status
                     when 'completed' then :green
                     when 'in_progress' then :yellow
                     else :white
                     end

      [
        todo.id,
        todo.title,
        todo.description || '-',
        @pastel.send(status_color, todo.status),
        format_date(todo.created_at)
      ]
    end

    table = TTY::Table.new(
      header: ['ID', 'Title', 'Description', 'Status', 'Created'],
      rows: rows
    )

    puts table.render(:unicode, padding: [0, 1])
    puts
  end

  def prompt_create_todo
    puts @pastel.bold("\n✨ Create New Todo\n")

    title = @prompt.ask('Title:', required: true) do |q|
      q.validate(/\S+/, 'Title cannot be empty')
    end

    description = @prompt.ask('Description (optional):')

    status = @prompt.select('Status:', %w[pending in_progress completed])

    { title: title, description: description, status: status }
  end

  def prompt_select_todo(todos)
    return nil if todos.empty?

    choices = todos.map { |todo| { name: "#{todo.id}: #{todo.title}", value: todo.id } }
    @prompt.select('Select a todo:', choices, per_page: 10)
  end

  def prompt_update_todo(todo)
    puts @pastel.bold("\n✏️  Update Todo: #{todo.title}\n")

    updates = {}

    if @prompt.yes?('Update title?')
      updates[:title] = @prompt.ask('New title:', default: todo.title, required: true)
    end

    if @prompt.yes?('Update description?')
      updates[:description] = @prompt.ask('New description:', default: todo.description || '')
    end

    if @prompt.yes?('Update status?')
      updates[:status] = @prompt.select('New status:',
                                        %w[pending in_progress completed],
                                        default: todo.status)
    end

    updates
  end

  def confirm_delete(todo)
    @prompt.yes?("Are you sure you want to delete '#{todo.title}'?")
  end

  def show_success(message)
    puts @pastel.green("\n✓ #{message}\n")
  end

  def show_error(message)
    puts @pastel.red("\n✗ #{message}\n")
  end

  def pause
    @prompt.keypress("\nPress any key to continue...")
  end

  def clear_screen
    system('clear') || system('cls')
  end

  private

  def format_date(date_string)
    return '-' unless date_string

    Time.parse(date_string).strftime('%Y-%m-%d %H:%M')
  rescue ArgumentError
    date_string
  end
end
