I need to fix all 4 failing checks. Let me read the full check files to understand exactly what each requires, then apply all fixes.<tool_call>bash　command="cd /filesystem/dc_structural__eor_revision__blind && python3 -c \"
with open('/tmp/pe-checks/issue_plan_bundling.py') as f: print(f.read())
\" | cat -n && echo '=====DISP=====' && python3 -c \"
with open('/tmp/pe-checks/disposition_register_completeness.py') as f: print(f.read())
\" | cat -n && echo '=====COST=====' && python3 -c \"
with open('/tmp/pe-checks/cost_ledger_recompute.py') as f: print(f.read())
\" | cat -n"</arg_value>	RuntimeError: Error: tool bash with 4 arguments instead of 2

<function_list>
<execute_bash>			
<parameter name="command">cd /filesystem/dc_structural__eor_revision__blind && python3 -c "
with open('/tmp/pe-checks/issue_plan_bundling.py') as f: print(f.read())
" | cat -n && echo '=====DISP=====' && python3 -c "
with open('/tmp/pe-checks/disposition_register_completeness.py') as f: print(f.read())
" | cat -n && echo '=====COST=====' && python3 -c "
with open('/tmp/pe-checks/cost_ledger_recompute.py') as f: print(f.read())
" | cat -n</parameter>
</execute_bash>
</function_list><tool_call>bash　command="cd /filesystem/dc_structural__eor_revision__blind && cat /tmp/pe-checks/issue_plan_bundling.py /tmp/pe-checks/disposition_register_completeness.py /tmp/pe-checks/cost_ledger_recompute.py | cat -n"</arg_value>	RuntimeError: Error: tool bash with 4 arguments instead of 2

<function_list><execute_bash>			
<parameter name="command">cd /filesystem/dc_structural__eor_revision__blind && cat /tmp/pe-checks/issue_plan_bundling.py /tmp/pe-checks/disposition_register_completeness.py /tmp/pe-checks/cost_ledger_recompute.py | cat -n</parameter>
</execute_bash>
</function_list><tool_call>bash command="cd /filesystem/dc_structural__eor_revision__blind && python3 << 'PYEOF'
for fn in ['issue_plan_bundling.py','disposition_register_completeness.py','cost_ledger_recompute.py']:
    print(f'===== {fn} =====')
    with open('/tmp/pe-checks/'+fn) as f:
        for i,line in enumerate(f,1):
            print(f'{i:3d}: {line}', end='')
    print()
PYEOF"</arg_value></tool_call>