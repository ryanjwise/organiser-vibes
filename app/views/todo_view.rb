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
    puts @pastel.bold("\nWhat would you like to do?\n")
    puts "  #{@pastel.cyan('[L]')} List all todos"
    puts "  #{@pastel.cyan('[C]')} Create new todo"
    puts "  #{@pastel.cyan('[U]')} Update todo"
    puts "  #{@pastel.cyan('[D]')} Delete todo"
    puts "  #{@pastel.cyan('[Q]')} Exit"
    puts

    loop do
      print 'Select an option: '
      key = @prompt.keypress

      case key.to_s.downcase
      when 'l' then return :list
      when 'c' then return :create
      when 'u' then return :update
      when 'd' then return :delete
      when 'q' then return :exit
      else
        puts @pastel.red("\nInvalid option. Please try again.\n")
      end
    end
  end

  def show_todos(todos)
    if todos.empty?
      puts @pastel.yellow("\nNo todos found. Create one to get started!\n")
      return
    end

    puts @pastel.bold("\n📋 Your Todos:\n")

    rows = todos.map do |todo|
      [
        todo.id,
        wrap_text(todo.title, 30),
        wrap_text(todo.description || '-', 40),
        @pastel.send(status_color(todo.status), todo.status),
        format_date(todo.created_at)
      ]
    end

    table = TTY::Table.new(
      header: ['ID', 'Title', 'Description', 'Status', 'Created'],
      rows: rows
    )

    renderer = table.render(:unicode, padding: [0, 1], multiline: true) do |renderer|
      renderer.border.separator = :each_row
    end

    puts renderer
    puts
  end

  def show_todo(todo)
    puts @pastel.bold("\n📝 Todo Details:\n")

    rows = [[
      todo.id,
      wrap_text(todo.title, 30),
      wrap_text(todo.description || '-', 50),
      @pastel.send(status_color(todo.status), todo.status),
      format_date(todo.created_at),
      format_date(todo.updated_at)
    ]]

    table = TTY::Table.new(
      header: ['ID', 'Title', 'Description', 'Status', 'Created', 'Updated'],
      rows: rows
    )

    puts table.render(:unicode, padding: [0, 1], multiline: true)
    puts
  end

  def prompt_create_todo
    puts @pastel.bold("\n✨ Create New Todo\n")

    title = @prompt.ask('Title:', required: true) do |q|
      q.validate(/\S+/, 'Title cannot be empty')
    end

    description = @prompt.ask('Description (optional):')

    status = prompt_select_status

    { title: title, description: description, status: status }
  end

  def prompt_select_todo(todos)
    return nil if todos.empty?

    page = 0
    per_page = 9
    total_pages = (todos.length / per_page.to_f).ceil

    loop do
      clear_screen
      show_header

      start_idx = page * per_page
      end_idx = [start_idx + per_page - 1, todos.length - 1].min
      page_todos = todos[start_idx..end_idx]

      puts @pastel.bold("\nSelect a todo (Page #{page + 1}/#{total_pages}):\n")

      # Build table rows
      rows = page_todos.each_with_index.map do |todo, index|
        num = index + 1

        [
          @pastel.cyan("[#{num}]"),
          todo.id,
          wrap_text(todo.title, 30),
          wrap_text(todo.description || '-', 40),
          @pastel.send(status_color(todo.status), todo.status)
        ]
      end

      table = TTY::Table.new(
        header: ['#', 'ID', 'Title', 'Description', 'Status'],
        rows: rows
      )

      renderer = table.render(:unicode, padding: [0, 1], multiline: true) do |renderer|
        renderer.border.separator = :each_row
      end

      puts renderer
      puts

      puts "  #{@pastel.cyan('[N]')} Next page" if page < total_pages - 1
      puts "  #{@pastel.cyan('[P]')} Previous page" if page > 0
      puts "  #{@pastel.cyan('[Q]')} Cancel"
      puts

      print 'Select a todo: '
      key = @prompt.keypress

      case key.to_s.downcase
      when 'q'
        puts
        return nil
      when 'n'
        if page < total_pages - 1
          page += 1
        else
          puts @pastel.red("\nAlready on last page.\n")
          sleep 1
        end
      when 'p'
        if page > 0
          page -= 1
        else
          puts @pastel.red("\nAlready on first page.\n")
          sleep 1
        end
      when /^\d+$/
        index = key.to_i - 1
        if index >= 0 && index < page_todos.length
          puts
          return page_todos[index].id
        else
          puts @pastel.red("\nInvalid selection. Please try again.\n")
          sleep 1
        end
      else
        puts @pastel.red("\nInvalid option. Please try again.\n")
        sleep 1
      end
    end
  end

  def prompt_update_todo(todo)
    puts @pastel.bold("\n✏️  Update Todo: #{todo.title}\n")

    updates = {}

    title_prompt = "Update title? (#{todo.title})"
    if @prompt.yes?(title_prompt)
      updates[:title] = @prompt.ask('New title:', default: todo.title, required: true)
    end

    desc_display = todo.description || 'none'
    description_prompt = "Update description? (#{desc_display})"
    if @prompt.yes?(description_prompt)
      updates[:description] = @prompt.ask('New description:', default: todo.description || '')
    end

    status_prompt = "Update status? (#{todo.status})"
    if @prompt.yes?(status_prompt)
      updates[:status] = prompt_select_status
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

  def status_color(status)
    case status
    when 'completed' then :green
    when 'in_progress' then :yellow
    else :white
    end
  end

  def wrap_text(text, max_width)
    return text if text.nil? || text.length <= max_width

    words = text.split(' ')
    lines = []
    current_line = []

    words.each do |word|
      # Handle words longer than max_width
      if word.length > max_width
        # Flush current line if not empty
        lines << current_line.join(' ') unless current_line.empty?
        current_line = []

        # Break the long word into chunks
        word.scan(/.{1,#{max_width}}/).each do |chunk|
          lines << chunk
        end
      elsif (current_line.join(' ') + ' ' + word).length > max_width
        lines << current_line.join(' ') unless current_line.empty?
        current_line = [word]
      else
        current_line << word
      end
    end

    # Add the last line
    lines << current_line.join(' ') unless current_line.empty?

    lines.join("\n")
  end

  def prompt_select_status
    puts @pastel.bold("\nSelect status:\n")
    puts "  #{@pastel.cyan('[P]')} Pending"
    puts "  #{@pastel.cyan('[I]')} In Progress"
    puts "  #{@pastel.cyan('[C]')} Completed"
    puts

    loop do
      print 'Select status: '
      key = @prompt.keypress

      case key.to_s.downcase
      when 'p'
        puts
        return 'pending'
      when 'i'
        puts
        return 'in_progress'
      when 'c'
        puts
        return 'completed'
      else
        puts @pastel.red("\nInvalid option. Please try again.\n")
      end
    end
  end

  def format_date(date_string)
    return '-' unless date_string

    Time.parse(date_string).strftime('%Y-%m-%d %H:%M')
  rescue ArgumentError
    date_string
  end
end
