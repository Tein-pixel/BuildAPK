artifact_name(App, Build, Artifact) :-
    atom_concat(App, Build, Artifact).
main :-
    artifact_name('buildapk-', 1, Artifact),
    writeln(Artifact).
