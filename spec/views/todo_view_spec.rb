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

  describe '#show_todo' do
    let(:todo) { Todo.create(title: 'Test Todo', description: 'Test Description', status: 'completed') }

    it 'displays a single todo with all details' do
      view.show_todo(todo)

      expect(output.string).to include('Todo Details')
      expect(output.string).to include('Test Todo')
      expect(output.string).to include('Test')
      expect(output.string).to include('Description')
      expect(output.string).to include('Updated')
    end

    it 'handles todos with no description' do
      todo_no_desc = Todo.create(title: 'No Description', status: 'pending')
      view.show_todo(todo_no_desc)

      expect(output.string).to include('No Description')
      expect(output.string).to include('-')
    end
  end

  describe '#wrap_text' do
    subject { view.send(:wrap_text, text, max_width) }

    context 'when text is shorter than max width' do
      let(:text) { 'Short text' }
      let(:max_width) { 20 }

      it 'returns the text unchanged' do
        expect(subject).to eq('Short text')
      end
    end

    context 'when text is nil' do
      let(:text) { nil }
      let(:max_width) { 20 }

      it 'returns nil' do
        expect(subject).to be_nil
      end
    end

    context 'when text needs wrapping' do
      let(:text) { 'This is a longer text that needs to be wrapped' }
      let(:max_width) { 20 }

      it 'wraps text to multiple lines' do
        expect(subject).to include("\n")
        lines = subject.split("\n")
        lines.each do |line|
          expect(line.length).to be <= max_width
        end
      end
    end

    context 'when text contains a very long word' do
      let(:text) { 'ThisIsAVeryLongWordThatExceedsMaxWidth' }
      let(:max_width) { 15 }

      it 'handles long words by breaking them into chunks' do
        lines = subject.split("\n")
        lines.each do |line|
          expect(line.length).to be <= max_width
        end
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

  describe '#show_main_menu' do
    let(:prompt) { instance_double(TTY::Prompt) }

    before do
      allow(TTY::Prompt).to receive(:new).and_return(prompt)
      allow(view).to receive(:instance_variable_get).with(:@prompt).and_return(prompt)
    end

    it 'displays menu options with keyboard shortcuts' do
      allow(prompt).to receive(:keypress).and_return('l')

      view.show_main_menu

      expect(output.string).to include('[L] List all todos')
      expect(output.string).to include('[C] Create new todo')
      expect(output.string).to include('[U] Update todo')
      expect(output.string).to include('[D] Delete todo')
      expect(output.string).to include('[Q] Exit')
    end

    it 'returns the correct action for the pressed key' do
      allow(prompt).to receive(:keypress).and_return('l')
      expect(view.show_main_menu).to eq(:list)
    end

    it 'handles uppercase keys' do
      allow(prompt).to receive(:keypress).and_return('C')
      expect(view.show_main_menu).to eq(:create)
    end

    it 'handles invalid keys by reprompting' do
      allow(prompt).to receive(:keypress).and_return('x', 'q')
      expect(view.show_main_menu).to eq(:exit)
    end
  end

  describe '#prompt_select_todo' do
    let(:prompt) { instance_double(TTY::Prompt) }
    let(:todos) do
      [
        Todo.create(title: 'Todo 1', description: 'Desc 1', status: 'pending'),
        Todo.create(title: 'Todo 2', description: 'Desc 2', status: 'completed')
      ]
    end

    before do
      allow(TTY::Prompt).to receive(:new).and_return(prompt)
      allow(view).to receive(:instance_variable_get).with(:@prompt).and_return(prompt)
    end

    it 'displays todos with number shortcuts' do
      allow(prompt).to receive(:keypress).and_return('1')

      view.prompt_select_todo(todos)

      expect(output.string).to include('[1]')
      expect(output.string).to include('Todo 1')
      expect(output.string).to include('[2]')
      expect(output.string).to include('Todo 2')
      expect(output.string).to include('Status')
    end

    it 'returns the selected todo id' do
      allow(prompt).to receive(:keypress).and_return('1')
      expect(view.prompt_select_todo(todos)).to eq(todos[0].id)
    end

    it 'returns nil for empty todos list' do
      expect(view.prompt_select_todo([])).to be_nil
    end

    it 'allows canceling with q' do
      allow(prompt).to receive(:keypress).and_return('q')
      expect(view.prompt_select_todo(todos)).to be_nil
    end
  end
end
