from queue import PriorityQueue
import sys


class Process:
    def __init__(self, name, priority, arrival_time, total_time, block_interval):
        self.name = name
        self.priority = priority
        self.arrival_time = arrival_time
        self.total_time = total_time
        self.block_interval = block_interval
        # Remaining CPU time needed
        self.time_remaining = total_time
        # CPU time accumulated since last block
        self.cpu_since_block = 0
        # Time at which the process finished (for turnaround time)
        self.completion_time = None

    # Comparison methods are unused directly (we store tuples in the queues),
    # but we'll keep them around in case they're helpful for debugging.
    def __lt__(self, other):
        return self.priority < other.priority

    def __le__(self, other):
        return self.priority <= other.priority

    def __eq__(self, other):
        return self.priority == other.priority

    def __ne__(self, other):
        return self.priority != other.priority

    def __gt__(self, other):
        return self.priority > other.priority

    def __ge__(self, other):
        return self.priority >= other.priority

    def __str__(self):
        return f"Process {self.name} with priority {self.priority}"


def validate_args():
    # We expect exactly three extra command-line args.
    if len(sys.argv) != 4:
        sys.exit(
            "The simulation requires an input file name, a time slice, and a block duration to run"
        )

    # Time slice
    try:
        time_slice = int(sys.argv[2])
    except ValueError:
        sys.exit("Time slice must be a number")

    # Block duration
    try:
        block_duration = int(sys.argv[3])
    except ValueError:
        sys.exit("Block duration must be a number")

    input_file_name = sys.argv[1]

    return time_slice, block_duration, input_file_name


def read_file(file_name):
    processes = []
    with open(file_name, "r") as file:
        for line in file:
            stripped_line = line.strip()
            # Skip blank lines and comments
            if not stripped_line or stripped_line.startswith("#"):
                continue
            tokens = stripped_line.split()
            if len(tokens) == 5:
                new_process = Process(
                    tokens[0],
                    int(tokens[1]),
                    int(tokens[2]),
                    int(tokens[3]),
                    int(tokens[4]),
                )
                processes.append(new_process)
    return processes


def main():
    time_slice, block_duration, input_file_name = validate_args()
    processes = read_file(input_file_name)

    # Queues:
    #  - arrival_q: (arrival_time, seq, process)
    #  - blocked_q: (unblock_time, seq, process)
    #  - ready_q:   (-priority, rr_order, process)
    arrival_q = PriorityQueue()
    blocked_q = PriorityQueue()
    ready_q = PriorityQueue()

    # Global monotonic counter for tie-breaking / round-robin order.
    seq_counter = 0

    # Populate arrival queue with all processes
    for p in processes:
        arrival_q.put((p.arrival_time, seq_counter, p))
        seq_counter += 1

    # Print header line
    print(f"timeSlice: {time_slice} blockDuration: {block_duration}")

    current_time = 0

    # Helper functions to move processes from arrival/blocked queues into ready_q
    def move_arrivals_and_unblocked(now):
        nonlocal seq_counter
        # Move all processes whose arrival_time <= now from arrival_q to ready_q
        while not arrival_q.empty() and arrival_q.queue[0][0] <= now:
            _, _, proc = arrival_q.get()
            ready_q.put((-proc.priority, seq_counter, proc))
            seq_counter += 1

        # Move all processes whose unblock_time <= now from blocked_q to ready_q
        while not blocked_q.empty() and blocked_q.queue[0][0] <= now:
            _, _, proc = blocked_q.get()
            # When a process becomes ready after blocking, its CPU since last block
            # is already reset at block time.
            ready_q.put((-proc.priority, seq_counter, proc))
            seq_counter += 1

    # Initially move any arrivals at time 0
    move_arrivals_and_unblocked(current_time)

    total_processes = len(processes)
    finished_processes = 0

    # Main simulation loop
    while finished_processes < total_processes:
        # If nothing is ready, the CPU is idle until the next arrival/unblock event.
        if ready_q.empty():
            # Determine next event time (arrival or unblock)
            next_times = []
            if not arrival_q.empty():
                next_times.append(arrival_q.queue[0][0])
            if not blocked_q.empty():
                next_times.append(blocked_q.queue[0][0])

            # If there are no more events, we're done.
            if not next_times:
                break

            next_event_time = min(next_times)
            idle_duration = next_event_time - current_time
            if idle_duration > 0:
                # Output idle interval
                print(f"{current_time}\t(IDLE)\t{idle_duration}\tI")
                current_time = next_event_time

            # Move processes that have now arrived or unblocked
            move_arrivals_and_unblocked(current_time)
            continue

        # Choose next process from ready_q
        _prio, _order, proc = ready_q.get()

        # Compute how long this process can run this turn
        time_to_completion = proc.time_remaining

        # If block_interval is 0 or negative, never block.
        if proc.block_interval > 0:
            time_until_block = proc.block_interval - proc.cpu_since_block
            if time_until_block <= 0:
                # Should not normally happen, but guard against it
                time_until_block = proc.block_interval
        else:
            time_until_block = float("inf")

        time_until_preempt = time_slice

        run_time = min(time_to_completion, time_until_block, time_until_preempt)

        # Determine why the interval ended
        if run_time == time_to_completion:
            end_reason = "T"
        elif run_time == time_until_block:
            end_reason = "B"
        else:
            end_reason = "P"

        # Output this CPU interval
        print(f"{current_time}\t{proc.name}\t{run_time}\t{end_reason}")

        # Advance simulation time and update process accounting
        current_time += run_time
        proc.time_remaining -= run_time
        proc.cpu_since_block += run_time

        if end_reason == "T":
            proc.completion_time = current_time
            finished_processes += 1
        elif end_reason == "B":
            proc.cpu_since_block = 0
            unblock_time = current_time + block_duration
            blocked_q.put((unblock_time, seq_counter, proc))
            seq_counter += 1
        else:
            # We'll requeue the preempted process *after* moving arrivals/unblocks
            pass

        # First, move any processes that arrived / unblocked during this slice
        move_arrivals_and_unblocked(current_time)

        # Now requeue the preempted process at the *back* of the ready queue
        if end_reason == "P":
            ready_q.put((-proc.priority, seq_counter, proc))
            seq_counter += 1

    # After simulation, compute and print average turnaround time
    if total_processes > 0:
        total_turnaround = 0.0
        for p in processes:
            if p.completion_time is None:
                # Should not happen, but guard against division by zero
                continue
            total_turnaround += p.completion_time - p.arrival_time
        avg_turnaround = total_turnaround / total_processes
        print(f"Average turnaround time: {avg_turnaround}")


if __name__ == "__main__":
    main()
