# frozen_string_literal: true

require_relative '../models/todo'
require_relative '../views/todo_view'

# Controller for managing todo operations
class TodoController
  def initialize
    @view = TodoView.new
  end

  def run
    Database.setup

    loop do
      @view.clear_screen
      @view.show_header

      action = @view.show_main_menu

      case action
      when :list
        list_todos
      when :create
        create_todo
      when :update
        update_todo
      when :delete
        delete_todo
      when :exit
        @view.show_success('Goodbye!')
        break
      end
    end
  end

  private

  # Helper method to handle common filter/sort UI loop
  # Yields todos to the caller when an action-specific operation needs to be performed
  # Returns :continue to break from the loop after a successful action
  def with_filtered_todos(empty_message:, menu_method:, menu_options: {}, pause_on_empty: false)
    search = nil
    status = 'all'
    sort = :smart

    loop do
      todos = Todo.query(search: search, status: status, sort: sort)

      @view.clear_screen
      @view.show_header
      @view.show_active_filters(search: search, status: status, sort: sort)

      if todos.empty?
        @view.show_error(empty_message)
        if @view.prompt_clear_filters
          search = nil
          status = 'all'
          sort = :smart
          next
        else
          @view.pause if pause_on_empty
          return
        end
      end

      @view.show_todos(todos)

      has_filters = (search && !search.empty?) || status != 'all' || sort != :smart
      action = @view.send(menu_method, has_filters: has_filters, **menu_options)

      case action
      when :search
        result = @view.prompt_search
        search = result unless result == :cancel
      when :filter
        result = @view.prompt_filter_status
        status = result unless result == :cancel
      when :sort
        result = @view.prompt_sort_option
        sort = result unless result == :cancel
      when :clear
        search = nil
        status = 'all'
        sort = :smart
      when :back
        return
      when :quit
        @view.show_success('Goodbye!')
        exit
      else
        # Let the caller handle custom actions (like :select)
        result = yield(action, todos) if block_given?
        return if result == :done
      end
    end
  end

  def has_active_filters?(search, status, sort)
    (search && !search.empty?) || status != 'all' || sort != :smart
  end

  def list_todos
    with_filtered_todos(
      empty_message: 'No todos found',
      menu_method: :show_list_actions_menu
    )
  end

  def create_todo
    attributes = @view.prompt_create_todo
    return if attributes.nil? # User cancelled

    todo = Todo.create(
      title: attributes[:title],
      description: attributes[:description],
      status: attributes[:status]
    )

    if todo
      @view.show_success("Todo '#{todo.title}' created successfully!")
    else
      @view.show_error('Failed to create todo')
    end

    @view.pause
  end

  def update_todo
    with_filtered_todos(
      empty_message: 'No todos available to update',
      menu_method: :show_update_delete_menu,
      menu_options: { action_verb: 'update' },
      pause_on_empty: true
    ) do |action, todos|
      if action == :select
        todo_id = @view.prompt_select_todo(todos)
        next unless todo_id

        todo = Todo.find(todo_id)
        unless todo
          @view.show_error('Todo not found')
          @view.pause
          next
        end

        updates = @view.prompt_update_todo(todo)

        if updates.empty?
          @view.show_error('No changes made')
        elsif todo.update(updates)
          @view.show_success("Todo '#{todo.title}' updated successfully!")
          @view.show_todo(todo)
        else
          @view.show_error('Failed to update todo')
        end

        @view.pause
        :done
      end
    end
  end

  def delete_todo
    with_filtered_todos(
      empty_message: 'No todos available to delete',
      menu_method: :show_update_delete_menu,
      menu_options: { action_verb: 'delete' },
      pause_on_empty: true
    ) do |action, todos|
      if action == :select
        todo_id = @view.prompt_select_todo(todos)
        next unless todo_id

        todo = Todo.find(todo_id)
        unless todo
          @view.show_error('Todo not found')
          @view.pause
          next
        end

        if @view.confirm_delete(todo)
          if todo.destroy
            @view.show_success("Todo '#{todo.title}' deleted successfully!")
          else
            @view.show_error('Failed to delete todo')
          end

          @view.pause
        end

        :done
      end
    end
  end
end
