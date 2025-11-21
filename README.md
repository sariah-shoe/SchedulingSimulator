# Sariah Shoemaker COMP-2362 Scheduling Simulator

This is an implementation of the Round-Robin scheduling algorithm with priorities. The input to the program must specify scheduler parameters: the time slice and the length of time that a process is unavailable to run when it blocks. Input will also include a list of processes to be scheduled.

**Example Commands**
```
python scheduling.py jobList1.txt 10 20
python scheduling.py jobList1.txt 10 50
python scheduling.py jobList2.txt 10 10
```

**Input File Format**<br>
```name priority arrival_time total_time block_interval```
- name is a sequence of non-blank characters representing the name of the process
- priority is the priority level for the process, from 1 to 9. A higher number indicates a process should take precedence over lower-numbered priority processes.
- arrival_time is the time at which the process arrives in the system
- total_time is the total amount of CPU time that will be used by the process
- block_interval is the interval at which the process will block for I/O. When a process blocks, it is unavailable to run for the time specified by the command line argument block_duration.