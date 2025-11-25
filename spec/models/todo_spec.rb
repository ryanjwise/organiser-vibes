# frozen_string_literal: true

require_relative '../../app/models/todo'

RSpec.describe Todo do
  describe '.create' do
    it 'creates a new todo with valid attributes' do
      todo = Todo.create(title: 'Test Todo', description: 'Test Description', status: 'pending')

      expect(todo).not_to be_nil
      expect(todo.title).to eq('Test Todo')
      expect(todo.description).to eq('Test Description')
      expect(todo.status).to eq('pending')
      expect(todo.id).not_to be_nil
    end

    it 'creates a todo without description' do
      todo = Todo.create(title: 'Simple Todo')

      expect(todo).not_to be_nil
      expect(todo.title).to eq('Simple Todo')
      expect(todo.description).to be_nil
      expect(todo.status).to eq('pending')
    end

    it 'returns nil for invalid status' do
      todo = Todo.create(title: 'Bad Status', status: 'invalid')

      expect(todo).to be_nil
    end

    it 'creates todos with different valid statuses' do
      pending_todo = Todo.create(title: 'Pending', status: 'pending')
      in_progress_todo = Todo.create(title: 'In Progress', status: 'in_progress')
      completed_todo = Todo.create(title: 'Completed', status: 'completed')

      expect(pending_todo.status).to eq('pending')
      expect(in_progress_todo.status).to eq('in_progress')
      expect(completed_todo.status).to eq('completed')
    end
  end

  describe '.all' do
    it 'returns an empty array when no todos exist' do
      expect(Todo.all).to eq([])
    end

    it 'returns all todos in descending order by created_at' do
      first = Todo.create(title: 'First')
      second = Todo.create(title: 'Second')
      third = Todo.create(title: 'Third')

      todos = Todo.all

      expect(todos.length).to eq(3)
      expect(todos.first.title).to eq('Third')
      expect(todos.last.title).to eq('First')
    end
  end

  describe '.find' do
    it 'finds a todo by id' do
      created = Todo.create(title: 'Find Me')
      found = Todo.find(created.id)

      expect(found).not_to be_nil
      expect(found.id).to eq(created.id)
      expect(found.title).to eq('Find Me')
    end

    it 'returns nil for non-existent id' do
      expect(Todo.find(999)).to be_nil
    end
  end

  describe '#update' do
    let(:todo) { Todo.create(title: 'Original', description: 'Original Description', status: 'pending') }

    it 'updates the title' do
      result = todo.update(title: 'Updated Title')

      expect(result).to be true
      expect(todo.title).to eq('Updated Title')
      expect(todo.description).to eq('Original Description')
    end

    it 'updates the description' do
      result = todo.update(description: 'New Description')

      expect(result).to be true
      expect(todo.description).to eq('New Description')
      expect(todo.title).to eq('Original')
    end

    it 'updates the status' do
      result = todo.update(status: 'completed')

      expect(result).to be true
      expect(todo.status).to eq('completed')
    end

    it 'updates multiple attributes at once' do
      result = todo.update(
        title: 'New Title',
        description: 'New Description',
        status: 'in_progress'
      )

      expect(result).to be true
      expect(todo.title).to eq('New Title')
      expect(todo.description).to eq('New Description')
      expect(todo.status).to eq('in_progress')
    end

    it 'returns false when no updates are provided' do
      result = todo.update({})

      expect(result).to be false
    end

    it 'ignores invalid status' do
      original_status = todo.status
      todo.update(status: 'invalid_status')

      expect(todo.status).to eq(original_status)
    end
  end

  describe '#destroy' do
    it 'deletes the todo' do
      todo = Todo.create(title: 'Delete Me')
      id = todo.id

      result = todo.destroy

      expect(result).to be true
      expect(Todo.find(id)).to be_nil
    end
  end

  describe '.destroy' do
    it 'deletes a todo by id' do
      todo = Todo.create(title: 'Delete by ID')
      id = todo.id

      result = Todo.destroy(id)

      expect(result).to be true
      expect(Todo.find(id)).to be_nil
    end

    it 'returns nil for non-existent id' do
      result = Todo.destroy(999)

      expect(result).to be_nil
    end
  end

  describe 'VALID_STATUSES' do
    it 'contains the expected statuses' do
      expect(Todo::VALID_STATUSES).to eq(%w[pending in_progress completed])
    end
  end
end
