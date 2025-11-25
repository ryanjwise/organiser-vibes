# frozen_string_literal: true

require_relative '../../app/views/todo_view'
require_relative '../../app/models/todo'

RSpec.describe TodoView do
  let(:view) { TodoView.new }
  let(:output) { StringIO.new }

  before do
    allow($stdout).to receive(:puts) { |msg| output.puts msg }
    allow($stdout).to receive(:print) { |msg| output.print msg }
  end

  describe '#show_header' do
    it 'displays the application header' do
      view.show_header

      expect(output.string).to include('Organiser')
      expect(output.string).to include('Personal TODO List')
    end
  end

  describe '#show_todos' do
    context 'when there are no todos' do
      it 'displays a message about no todos' do
        view.show_todos([])

        expect(output.string).to include('No todos found')
      end
    end

    context 'when there are todos' do
      let(:todos) do
        [
          Todo.create(title: 'Test 1', description: 'Desc 1', status: 'pending'),
          Todo.create(title: 'Test 2', description: 'Desc 2', status: 'completed')
        ]
      end

      it 'displays the todos in a table' do
        view.show_todos(todos)

        expect(output.string).to include('Your Todos')
        expect(output.string).to include('Test 1')
        expect(output.string).to include('Test 2')
      end
    end
  end

  describe '#show_success' do
    it 'displays a success message' do
      view.show_success('Operation completed')

      expect(output.string).to include('Operation completed')
    end
  end

  describe '#show_error' do
    it 'displays an error message' do
      view.show_error('Something went wrong')

      expect(output.string).to include('Something went wrong')
    end
  end

  describe '#clear_screen' do
    it 'clears the screen' do
      expect(view).to receive(:system).with('clear').and_return(true)
      view.clear_screen
    end

    it 'falls back to cls on Windows' do
      expect(view).to receive(:system).with('clear').and_return(nil)
      expect(view).to receive(:system).with('cls').and_return(true)
      view.clear_screen
    end
  end
end
