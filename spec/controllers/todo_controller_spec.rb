# frozen_string_literal: true

require_relative '../../app/controllers/todo_controller'

RSpec.describe TodoController do
  let(:controller) { TodoController.new }
  let(:view) { instance_double(TodoView) }

  before do
    allow(TodoView).to receive(:new).and_return(view)
    allow(view).to receive(:clear_screen)
    allow(view).to receive(:show_header)
    allow(view).to receive(:pause)
  end

  describe '#initialize' do
    it 'creates a new controller with a view' do
      expect(controller).to be_a(TodoController)
    end
  end

  describe 'list_todos' do
    it 'retrieves and displays all todos' do
      todos = [
        Todo.create(title: 'Test 1'),
        Todo.create(title: 'Test 2')
      ]

      # show_main_menu is called multiple times in the main loop
      # After :list is selected, list_todos calls with_filtered_todos
      # which shows the todos and then calls show_list_actions_menu
      # When :back is returned, we exit list_todos and loop back to show_main_menu
      # Then :exit breaks the main loop
      allow(view).to receive(:show_main_menu).and_return(:list, :exit)
      allow(view).to receive(:show_todos)
      allow(view).to receive(:show_active_filters)
      allow(view).to receive(:show_list_actions_menu).and_return(:back)
      allow(view).to receive(:show_success)

      controller.run

      expect(view).to have_received(:show_todos).with(kind_of(Array))
    end
  end

  describe 'create_todo' do
    it 'creates a new todo with user input' do
      allow(view).to receive(:show_main_menu).and_return(:create, :exit)
      allow(view).to receive(:prompt_create_todo).and_return(
        { title: 'New Todo', description: 'Description', status: 'pending' }
      )
      allow(view).to receive(:show_success)
      allow(view).to receive(:pause)

      expect { controller.run }.to change { Todo.all.count }.by(1)
    end

    it 'shows error when creation fails' do
      allow(view).to receive(:show_main_menu).and_return(:create, :exit)
      allow(view).to receive(:prompt_create_todo).and_return(
        { title: 'Bad Todo', description: nil, status: 'invalid' }
      )
      allow(view).to receive(:show_error)
      allow(view).to receive(:show_success)
      allow(view).to receive(:pause)

      controller.run

      expect(view).to have_received(:show_error)
    end
  end

  describe 'update_todo' do
    it 'shows error when no todos exist' do
      allow(view).to receive(:show_main_menu).and_return(:update, :exit)
      allow(view).to receive(:show_active_filters)
      allow(view).to receive(:show_error)
      allow(view).to receive(:prompt_clear_filters).and_return(false)
      allow(view).to receive(:show_success)
      allow(view).to receive(:pause)

      controller.run

      expect(view).to have_received(:show_error).with('No todos available to update')
    end

    it 'updates an existing todo' do
      todo = Todo.create(title: 'Original')

      allow(view).to receive(:show_main_menu).and_return(:update, :exit)
      allow(view).to receive(:show_active_filters)
      allow(view).to receive(:show_todos)
      allow(view).to receive(:show_update_delete_menu).and_return(:select)
      allow(view).to receive(:prompt_select_todo).and_return(todo.id)
      allow(view).to receive(:prompt_update_todo).and_return({ title: 'Updated' })
      allow(view).to receive(:show_success)
      allow(view).to receive(:show_todo)
      allow(view).to receive(:pause)

      controller.run

      updated = Todo.find(todo.id)
      expect(updated.title).to eq('Updated')
    end
  end

  describe 'delete_todo' do
    it 'shows error when no todos exist' do
      allow(view).to receive(:show_main_menu).and_return(:delete, :exit)
      allow(view).to receive(:show_active_filters)
      allow(view).to receive(:show_error)
      allow(view).to receive(:prompt_clear_filters).and_return(false)
      allow(view).to receive(:show_success)
      allow(view).to receive(:pause)

      controller.run

      expect(view).to have_received(:show_error).with('No todos available to delete')
    end

    it 'deletes a todo when confirmed' do
      todo = Todo.create(title: 'Delete Me')

      allow(view).to receive(:show_main_menu).and_return(:delete, :exit)
      allow(view).to receive(:show_active_filters)
      allow(view).to receive(:show_todos)
      allow(view).to receive(:show_update_delete_menu).and_return(:select)
      allow(view).to receive(:prompt_select_todo).and_return(todo.id)
      allow(view).to receive(:confirm_delete).and_return(true)
      allow(view).to receive(:show_success)
      allow(view).to receive(:pause)

      expect { controller.run }.to change { Todo.all.count }.by(-1)
    end

    it 'does not delete when not confirmed' do
      todo = Todo.create(title: 'Keep Me')

      allow(view).to receive(:show_main_menu).and_return(:delete, :exit)
      allow(view).to receive(:show_active_filters)
      allow(view).to receive(:show_todos)
      allow(view).to receive(:show_update_delete_menu).and_return(:select)
      allow(view).to receive(:prompt_select_todo).and_return(todo.id)
      allow(view).to receive(:confirm_delete).and_return(false)
      allow(view).to receive(:show_success)
      allow(view).to receive(:pause)

      expect { controller.run }.not_to change { Todo.all.count }
    end
  end

  describe 'exit' do
    it 'exits the application gracefully' do
      allow(view).to receive(:show_main_menu).and_return(:exit)
      allow(view).to receive(:show_success)

      controller.run

      expect(view).to have_received(:show_success).with('Goodbye!')
    end
  end
end
