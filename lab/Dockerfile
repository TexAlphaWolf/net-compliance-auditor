# A throwaway "network device": an SSH server that serves a canned running-config for any command, so netdrift
# can collect it over real SSH and check it. Nothing here is exposed outside the container.
FROM python:3.13-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends openssh-server openssh-client git \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p /run/sshd /etc/netdevice

# The device user. It needs a real shell because OpenSSH runs the forced command as `$SHELL -c ...`;
# ForceCommand (in sshd_config) still restricts every login to just printing the running-config.
RUN useradd -m -s /bin/bash netops \
    && echo 'netops:LabPass123!' | chpasswd

COPY lab/device.conf /etc/netdevice/running-config
COPY lab/sshd_config /etc/ssh/sshd_config.d/netdevice.conf

# netdrift with the SSH collector, used by the lab runner.
WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
RUN pip install --no-cache-dir ".[collect]"

COPY lab/run_lab.sh /usr/local/bin/run_lab.sh
RUN chmod +x /usr/local/bin/run_lab.sh

WORKDIR /work
CMD ["/usr/local/bin/run_lab.sh"]
