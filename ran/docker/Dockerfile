FROM ubuntu:20.04

ENV DEBIAN_FRONTEND=noninteractive
ENV TZ=Asia/Kolkata
RUN ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone
RUN apt-get update && apt-get install -y tzdata
#FROM ubuntu:20.04

RUN apt-get update && apt-get install -y bash libzmq5
#RUN apt-get update && apt-get install -y libmbedtls-dev
#RUN apt-get update && apt-get install -y bash libzmq3-dev libmbedtls-dev

#RUN apt-get update && apt-get install -y apt-utils
#RUN apt-get update && apt-get install -y tzdata && \
#    ln -fs /usr/share/zoneinfo/Asia/Kolkata /etc/localtime && \
#    dpkg-reconfigure -f noninteractive tzdata

#RUN apt-get update && apt-get install -y \
#    autoconf automake build-essential ccache cmake cpufrequtils doxygen ethtool g++ git inetutils-tools \
#    libboost-all-dev libncurses-dev libusb-1.0-0 libusb-1.0-0-dev libusb-dev python3-dev \
#    python3-mako python3-numpy python3-requests python3-scipy python3-setuptools python3-ruamel.yaml \
#    libfftw3-dev libmbedtls-dev libsctp-dev libyaml-cpp-dev libgtest-dev libzmq3-dev

#RUN apt-get install libzmq3-dev
RUN apt-get update && \
    apt-get install -y build-essential cmake wget

WORKDIR /tmp
RUN wget https://github.com/Mbed-TLS/mbedtls/archive/refs/tags/mbedtls-2.7.19.tar.gz && \
    tar xzf mbedtls-2.7.19.tar.gz && \
    cd mbedtls-mbedtls-2.7.19 && \
    cmake -DUSE_SHARED_MBEDTLS_LIBRARY=On . && \
    make && \
    make install

RUN echo "/usr/local/lib" > /etc/ld.so.conf.d/mbedtls.conf && ldconfig
RUN rm -rf /tmp/mbedtls-mbedtls-2.7.19 /tmp/mbedtls-2.7.19.tar.gz

WORKDIR /srsran

COPY ./gnb ./gnb
COPY ./srscu ./srscu
COPY ./srsdu ./srsdu

RUN chmod +x ./gnb ./srscu ./srsdu

VOLUME ["/srsran/config"]

CMD ["/bin/bash"]
