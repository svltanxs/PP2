from configparser import ConfigParser

def load_config(filename='datebase.ini' , section='postgresql'):
    parser = ConfigParser()
    parser.read(filename)

    if not parser.has_section(section):
        raise Exception(f"section {section} not found")
    return dict(parser[section])
if __name__ == '__main__':
    config = load_config()
    print(config)
