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

  def list_todos
    todos = Todo.all
    @view.show_todos(todos)
    @view.pause
  end

  def create_todo
    attributes = @view.prompt_create_todo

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
    todos = Todo.all

    if todos.empty?
      @view.show_error('No todos available to update')
      @view.pause
      return
    end

    @view.show_todos(todos)
    todo_id = @view.prompt_select_todo(todos)
    return unless todo_id

    todo = Todo.find(todo_id)
    unless todo
      @view.show_error('Todo not found')
      @view.pause
      return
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
  end

  def delete_todo
    todos = Todo.all

    if todos.empty?
      @view.show_error('No todos available to delete')
      @view.pause
      return
    end

    @view.show_todos(todos)
    todo_id = @view.prompt_select_todo(todos)
    return unless todo_id

    todo = Todo.find(todo_id)
    unless todo
      @view.show_error('Todo not found')
      @view.pause
      return
    end

    return unless @view.confirm_delete(todo)

    if todo.destroy
      @view.show_success("Todo '#{todo.title}' deleted successfully!")
    else
      @view.show_error('Failed to delete todo')
    end

    @view.pause
  end
end
