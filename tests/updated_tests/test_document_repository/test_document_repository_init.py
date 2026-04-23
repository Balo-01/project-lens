def test_init_wires_dependencies(repo, info_logger, error_logger):
    assert repo._logger_info is info_logger
    assert repo._logger_error is error_logger
