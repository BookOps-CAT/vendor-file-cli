# vendor-file-cli
CLI tool to retrieve files from vendor servers.

## Setup
### Install with uv
1. Clone repository
2. Navigate to project directory in terminal
3. Install dependencies with `$ uv sync`



## Usage
```
$ fetch all-vendor-files
```

This project provides a command line interface to connect to and retrieve files from vendors using FTP/SFTP. Files are copied to the vendor's directory on BookOps' NSDROP SFTP server. Credentials are read from a local `yaml` file or environment variables. 

This CLI can also validate MARC records using the models defined in [record-validator](https://github.com/BookOps-CAT/record-validator). Currently this tool is able to validate records for Eastview, Leila, and Amalivre. 

### Commands
The following information is also available using `validator --help`

#### Available commands

##### Retrieve files for a specified vendor within a specific timeframe

`$ fetch vendor-files`
 - `-v`/`--vendor` vendor whose files you would like to validate
 - `-d`/`--day` number of days to go back and retrieve files from

Retrieves files for a specified vendor within the specified timeframe. If `--day` is not provided, all files will be retrieved. If the file already exists in the corresponding directory on NSDROP, it will be skipped. Command accepts one arg passed to `-v`/`--vendor`, eg. to fetch files from Eastview created within the last 10 days:
   `$ fetch vendor-files -v eastview -d 10`
