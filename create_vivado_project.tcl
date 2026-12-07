# Create a simulation-ready Vivado project for the Boolean Verilog solver.
# Run from any directory with:
#   vivado -mode batch -source create_vivado_project.tcl

# Keep the script path as given. Vivado's Tcl path normalizer can collapse
# OneDrive redirected Desktop paths to a different, unwritable directory.
set script_dir [file dirname [info script]]
set project_dir [file join $script_dir vivado_project]
file mkdir $project_dir

create_project -force boolean_verilog [file join $project_dir boolean_verilog] -part xc7a35tcpg236-1

set rtl_files [list \
    [file join $script_dir qm_core.v] \
    [file join $script_dir qm_chart.v] \
    [file join $script_dir qm_top.v]]
add_files -norecurse -fileset sources_1 $rtl_files
set_property top qm_top [get_filesets sources_1]

add_files -norecurse -fileset sim_1 [file join $script_dir tb_manual.v]
set_property top tb_manual [get_filesets sim_1]
set_property xsim.simulate.runtime all [get_filesets sim_1]

update_compile_order -fileset sources_1
update_compile_order -fileset sim_1
puts "Created simulation project: [file join $project_dir boolean_verilog.xpr]"
